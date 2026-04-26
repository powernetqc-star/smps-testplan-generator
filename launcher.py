"""
SMPS Test Plan Generator Launcher
Double-click to start Flask server + auto-open browser.
Works both standalone and as PyInstaller exe.
"""
import sys
import os
import threading
import time
import webbrowser
import traceback


def main():
    PORT = 5000

    print("=" * 50)
    print("  SMPS Test Plan Generator Starting...")
    print(f"  http://localhost:{PORT}")
    print("  Browser will open automatically.")
    print("  Press Ctrl+C to stop.")
    print("=" * 50)

    # Auto-open browser after short delay
    def open_browser():
        time.sleep(2)
        webbrowser.open(f"http://localhost:{PORT}")

    threading.Thread(target=open_browser, daemon=True).start()

    # Set up paths for PyInstaller
    if getattr(sys, "_MEIPASS", None):
        base = sys._MEIPASS
        template_folder = os.path.join(base, "templates")
        static_folder = os.path.join(base, "static")
    else:
        base = os.path.dirname(os.path.abspath(__file__))
        template_folder = os.path.join(base, "templates")
        static_folder = os.path.join(base, "static")

    # Import and configure Flask app
    from app_flask import app
    app.template_folder = template_folder
    app.static_folder = static_folder

    # Run Flask
    app.run(host="127.0.0.1", port=PORT, debug=False, use_reloader=False)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nShutting down...")
    except Exception:
        traceback.print_exc()
        input("\nError occurred. Press Enter to exit...")
