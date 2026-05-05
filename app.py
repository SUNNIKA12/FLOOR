# =============================================================================
# STUDENT 1 — Backend & Flask Application
# Responsible for: routes, input validation, statistics, error handling
# =============================================================================

from flask import Flask, render_template, request, session, send_file
from layout_engine import generate_layout
from renderer import save_layout_image
from ai_model import predict_layout_params
import os
import secrets

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)  # Generate secure secret key for sessions

static_dir = os.path.join(os.path.dirname(__file__), 'static')
os.makedirs(static_dir, exist_ok=True)


@app.route('/')
def home():
    return render_template('index.html')


@app.route('/generate', methods=['POST'])
def generate():
    try:
        plot_width  = int(request.form.get('width',  0))
        plot_height = int(request.form.get('height', 0))
        rooms       = int(request.form.get('rooms',  0))
        floors      = int(request.form.get('floors', 1))
        include_master = request.form.get('include_master') == '1'
        color_style = request.form.get('color_style') == '1'

        # ── validation ────────────────────────────────────────────────────────
        if not (5 <= plot_width  <= 100):
            return render_template('index.html',
                                   error="Plot width must be between 5 and 100 meters")
        if not (5 <= plot_height <= 100):
            return render_template('index.html',
                                   error="Plot height must be between 5 and 100 meters")
        if not (1 <= rooms <= 30):
            return render_template('index.html',
                                   error="Number of rooms must be between 1 and 30")
        if not (1 <= floors <= 3):
            return render_template('index.html',
                                   error="Number of floors must be between 1 and 3")

        # ── generate ──────────────────────────────────────────────────────────
        layouts = generate_layout(plot_width, plot_height, rooms, include_master, floors)

        if not layouts:
            return render_template('index.html',
                                   error="Failed to generate layout. Try different parameters.")

        # Generate images for each floor
        style = 'color' if color_style else 'bw'
        save_layout_image(layouts, plot_width, plot_height, style=style)

        # Store layout data in session for PDF export
        # Convert layouts to JSON-serializable format
        session['last_layout'] = {
            'layouts': layouts,  # Already JSON-serializable (list of dicts)
            'plot_width': plot_width,
            'plot_height': plot_height,
            'style': style
        }
        session.modified = True  # Ensure session is saved

        # ── statistics ────────────────────────────────────────────────────────
        total_area = sum(r['width'] * r['height'] for floor_layout in layouts for r in floor_layout)
        plot_area  = plot_width * plot_height * floors
        coverage   = (total_area / plot_area) * 100
        total_rooms = sum(len(floor_layout) for floor_layout in layouts)

        # ── AI model predictions (shown in UI) ────────────────────────────────
        ai_params = predict_layout_params(plot_width, plot_height, rooms)

        return render_template('index.html',
                               image="layout.png",
                               layouts=layouts,
                               floors=floors,
                               ai_params=ai_params,
                               stats={
                                   'total_area': round(total_area, 2),
                                   'plot_area':  plot_area,
                                   'coverage':   round(coverage, 2),
                                   'rooms':      total_rooms,
                                   'floors':     floors,
                               })

    except ValueError:
        return render_template('index.html',
                               error="Invalid input. Please enter valid numbers.")
    except Exception as e:
        return render_template('index.html',
                               error=f"An error occurred: {str(e)}")


@app.route('/export-pdf')
def export_pdf():
    """Export the last generated layout as a high-quality PDF"""
    try:
        # Retrieve layout data from session
        layout_data = session.get('last_layout')
        
        if not layout_data:
            print("ERROR: No layout data in session")
            return "No layout available. Please generate a floor plan first.", 400
        
        print(f"Session data keys: {layout_data.keys()}")
        
        layouts = layout_data['layouts']
        plot_width = layout_data['plot_width']
        plot_height = layout_data['plot_height']
        style = layout_data['style']
        
        print(f"Generating PDF: {plot_width}x{plot_height}, {len(layouts)} floors, style={style}")
        
        # Generate high-quality PDF (600 DPI)
        pdf_path = save_layout_image(layouts, plot_width, plot_height, 
                                     style=style, dpi=600, format='pdf')
        
        print(f"PDF generated at: {pdf_path}")
        
        # Check if file exists
        if not os.path.exists(pdf_path):
            return f"PDF file not found at {pdf_path}", 500
        
        # Send PDF file for download
        return send_file(
            pdf_path,
            mimetype='application/pdf',
            as_attachment=True,
            download_name='floor_plan.pdf'
        )
    
    except Exception as e:
        print(f"ERROR in export_pdf: {str(e)}")
        import traceback
        traceback.print_exc()
        return f"Error generating PDF: {str(e)}", 500


if __name__ == '__main__':
    app.run(debug=True)
