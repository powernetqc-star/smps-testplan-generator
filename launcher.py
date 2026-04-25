"""
SMPS Test Plan Generator Launcher - PyInstaller exe entry point
Double-click to start Streamlit server + auto-open browser
"""
import sys
import os
import multiprocessing
import traceback

if os.environ.get("SMPS_CHILD") == "1":
    try:
        if getattr(sys, "_MEIPASS", None):
            app_path = os.path.join(sys._MEIPASS, "app.py")
        else:
            app_path = os.path.join(os.path.dirname(__file__), "app.py")

        sys.argv = [
            "streamlit", "run", app_path,
            "--global.developmentMode", "false",
            "--server.port", "8502",
            "--server.headless", "true",
            "--server.fileWatcherType", "none",
            "--browser.gatherUsageStats", "false",
        ]
        from streamlit.web import cli as stcli
        stcli.main()
    except Exception:
        traceback.print_exc()
        input("\nError occurred. Please capture the above message. Press Enter to exit...")

elif __name__ == "__main__":
    multiprocessing.freeze_support()

    try:
        import subprocess
        import threading
        import time
        import webbrowser

        PORT = 8502

        print("=" * 50)
        print("  SMPS Test Plan Generator Starting...")
        print("  Browser will open automatically.")
        print("  DO NOT close this window!")
        print("=" * 50)

        def open_browser():
            time.sleep(5)
            webbrowser.open(f"http://localhost:{PORT}")

        threading.Thread(target=open_browser, daemon=True).start()

        env = os.environ.copy()
        env["SMPS_CHILD"] = "1"

        exe = sys.executable
        subprocess.run([exe], env=env)
    except Exception:
        traceback.print_exc()
        input("\nError occurred. Please capture the above message. Press Enter to exit...")
