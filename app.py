from flask import Flask, render_template, request, jsonify, url_for
import pandas as pd
import json
import re
import os

app = Flask(__name__, static_folder='static', template_folder='templates')

CSV_PATH = os.path.join(os.path.dirname(__file__), 'final_anomaly_results.csv')

def load_anomaly_data():
    """Safely load the anomaly results CSV."""
    try:
        df = pd.read_csv(CSV_PATH, dtype=str).fillna('')
    except Exception as e:
        print("CSV load error:", e)
        return pd.DataFrame()

    # Ensure Invoice_Number exists
    if 'Invoice_Number' not in df.columns:
        df['Invoice_Number'] = [f"INV{i+1:03d}" for i in range(len(df))]
    return df


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/dashboard')
def dashboard():
    df = load_anomaly_data()

    # Detect anomaly column
    anomaly_col = None
    for col in df.columns:
        if re.search(r"anomal", col, re.IGNORECASE):
            anomaly_col = col
            break
    if not anomaly_col:
        anomaly_col = df.columns[-1]  # fallback to last column

    # Count frequencies of anomaly factors
    factor_counts = {}
    for anomalies in df[anomaly_col].astype(str):
        for factor in re.split(r'[|,;/]+', anomalies):
            f = factor.strip()
            if f:
                factor_counts[f] = factor_counts.get(f, 0) + 1

    if not factor_counts:
        factor_counts = {"No anomaly data": 1}

    # Sort and take top 15
    factor_counts = dict(sorted(factor_counts.items(), key=lambda x: x[1], reverse=True)[:15])

    chart_data = {
        "factors": list(factor_counts.keys()),
        "counts": list(factor_counts.values())
    }

    stats = {
        "total": len(df),
        "unique_factors": len(factor_counts),
    }

    return render_template('dashboard.html', stats=stats, chart_data=json.dumps(chart_data))


@app.route('/search', methods=['POST'])
def search():
    df = load_anomaly_data()
    data = request.get_json() or {}
    invoice = data.get('invoice_number', '').strip()

    if not invoice:
        return jsonify({"success": False, "message": "Please provide an invoice number."}), 400

    result = df[df['Invoice_Number'].astype(str).str.contains(invoice, case=False, na=False)]

    if result.empty:
        return jsonify({"success": False, "message": "Invoice not found"}), 404

    return jsonify({
        "success": True,
        "count": len(result),
        "results": result.to_dict(orient='records')
    })


if __name__ == '__main__':
    app.run(debug=True, port=5000)
