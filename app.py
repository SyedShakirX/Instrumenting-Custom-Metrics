from flask import Flask, render_template, Response
from prometheus_flask_exporter import PrometheusMetrics
from prometheus_client import generate_latest

app = Flask(__name__)
metrics = PrometheusMetrics(app)

# Add app info metric
metrics.info('app_info', 'Personal web app by Syed Shakir', version='1.0')

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/metrics')
def metrics_view():
    # CORRECT FIX: Use prometheus_client directly
    return Response(generate_latest(), mimetype='text/plain')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)

