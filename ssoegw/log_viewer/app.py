from flask import Flask, render_template
import subprocess

app = Flask(__name__)

@app.route('/')
def show_logs():
    result = subprocess.run(['journalctl', '-u', 'shift_management.service', '--no-pager', '--lines=5000'], capture_output=True, text=True)
    logs = result.stdout
    return render_template('logs.html', logs=logs.splitlines())

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)