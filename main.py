"""
Insight 360: AI-Powered Business Intelligence & Customer Analytics Platform
Main CLI Entrypoint & Runner
"""

import sys
import argparse
import subprocess
from pathlib import Path
from config.settings import settings
from src.data_cleaning.dataset_inspector import DatasetInspector
from src.pipeline import pipeline


def run_diagnostics():
    """Run comprehensive environment, setup, and dataset diagnostics."""
    print("=" * 75)
    print("INSIGHT 360: AI-Powered Business Intelligence & Customer Analytics Platform")
    print("=" * 75)
    print(f"Base Directory:       {settings.BASE_DIR}")
    print(f"Data Raw Directory:   {settings.DATA_RAW_DIR}")
    print(f"Data Processed Dir:   {settings.DATA_PROCESSED_DIR}")
    print(f"Database Target:      {settings.DB_USER}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}")
    print(f"LLM Provider:         {settings.LLM_PROVIDER}")
    print("-" * 75)

    # Check raw datasets
    inspector = DatasetInspector()
    status = inspector.check_file_status()

    print(f"Raw Dataset Check:    {status['present_count']} / {len(settings.EXPECTED_RAW_FILES)} files present")

    if status["all_present"]:
        print("[SUCCESS] All required Olist raw datasets are present and verified.")
    else:
        print("[INFO] Benchmark generator is active and will auto-populate missing datasets on pipeline run.")

    print("=" * 75)
    return status


def launch_app():
    """Launch the Streamlit web application."""
    print("\n[STARTING] Launching Insight 360 Streamlit Web Application...")
    app_path = settings.BASE_DIR / "app" / "streamlit_app.py"
    cmd = [sys.executable, "-m", "streamlit", "run", str(app_path)]
    try:
        subprocess.run(cmd)
    except KeyboardInterrupt:
        print("\nInsight 360 Application stopped gracefully.")


def main():
    parser = argparse.ArgumentParser(description="Insight 360 Platform CLI")
    parser.add_argument("--diagnostics", action="store_true", help="Run system diagnostics")
    parser.add_argument("--pipeline", action="store_true", help="Execute full data cleaning & ML pipeline")
    parser.add_argument("--app", action="store_true", help="Launch Streamlit web application")

    args = parser.parse_args()

    if args.diagnostics:
        run_diagnostics()
    elif args.pipeline:
        print("Executing full data pipeline...")
        res = pipeline.run_full_pipeline()
        print("Pipeline Result:", res)
    elif args.app:
        launch_app()
    else:
        # Default behavior: run diagnostics and offer app launch
        run_diagnostics()
        print("\nCommands available:")
        print("  python main.py --app       -> Launch the web application")
        print("  python main.py --pipeline  -> Re-run full data & ML pipeline")
        print("  pytest                     -> Run full test suite\n")


if __name__ == "__main__":
    main()
