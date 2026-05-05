# =============================================================================
# AI MODEL — Room Dimension Predictor (MLP Neural Network)
# =============================================================================

import torch
import torch.nn as nn
import random
import os

_WEIGHTS_PATH = os.path.join(os.path.dirname(__file__), 'room_predictor.pt')


class RoomPredictor(nn.Module):
    """3-layer MLP: (width, height, rooms) → (pub_ratio, priv_ratio, eh_width, bath_cap)"""
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(3, 64),  nn.ReLU(),
            nn.Linear(64, 128), nn.ReLU(),
            nn.Linear(128, 64), nn.ReLU(),
            nn.Linear(64, 4),  nn.Sigmoid(),
        )

    def forward(self, x):
        return self.net(x)


def _make_training_data(n=4000):
    X, y = [], []
    for _ in range(n):
        w = random.uniform(8, 50)
        h = random.uniform(8, 50)
        r = random.randint(3, 12)

        pub   = max(0.30, min(0.50, (0.40 if h < 20 else 0.35) + random.gauss(0, 0.02)))
        priv  = max(0.35, min(0.55, 0.45 + (r - 5) * 0.01     + random.gauss(0, 0.02)))
        eh    = max(0.15, min(0.35, (0.22 if w > 20 else 0.28) + random.gauss(0, 0.02)))
        bath  = max(0.15, min(0.40, (0.25 if r > 6 else 0.30)  + random.gauss(0, 0.01)))

        X.append([w / 50.0, h / 50.0, r / 20.0])
        y.append([pub, priv, eh, bath])

    return (torch.tensor(X, dtype=torch.float32),
            torch.tensor(y, dtype=torch.float32))


def _train():
    model = RoomPredictor()
    opt   = torch.optim.Adam(model.parameters(), lr=0.002)
    loss_fn = nn.MSELoss()
    X, y  = _make_training_data(4000)

    model.train()
    for _ in range(60):
        opt.zero_grad()
        loss_fn(model(X), y).backward()
        opt.step()

    model.eval()
    torch.save(model.state_dict(), _WEIGHTS_PATH)
    return model


# ── Load or train once at import time (not during a request) ──────────────────
_MODEL = None

def _load():
    global _MODEL
    m = RoomPredictor()
    if os.path.exists(_WEIGHTS_PATH):
        try:
            m.load_state_dict(
                torch.load(_WEIGHTS_PATH, map_location='cpu', weights_only=True)
            )
            m.eval()
            _MODEL = m
            return
        except Exception:
            pass   # weights corrupt / wrong version — retrain
    _MODEL = _train()

_load()   # runs once when the module is imported


# ── Public API ────────────────────────────────────────────────────────────────

def predict_layout_params(plot_width, plot_height, num_rooms):
    """Return AI-predicted layout ratios as a dict."""
    inp = torch.tensor(
        [[plot_width / 50.0, plot_height / 50.0, num_rooms / 20.0]],
        dtype=torch.float32,
    )
    with torch.no_grad():
        out = _MODEL(inp).squeeze().tolist()

    return {
        'pub_ratio':  round(float(out[0]), 3),
        'priv_ratio': round(float(out[1]), 3),
        'eh_width':   round(float(out[2]), 3),
        'bath_cap':   round(float(out[3]), 3),
    }
