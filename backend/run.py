import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from app import create_app, socketio

if __name__ == '__main__':
    app = create_app()
    port = int(os.environ.get('FLASK_PORT', 5050))
    print(f"OGB Backend starting on port {port}")
    socketio.run(app, host='0.0.0.0', port=port, debug=False, allow_unsafe_werkzeug=True)
