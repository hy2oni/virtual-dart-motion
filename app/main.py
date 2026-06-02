from pathlib import Path
import subprocess
import sys

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request

from src.simulate_board import read_hit_position


app = FastAPI()

templates = Jinja2Templates(
    directory="app/templates"
)

app.mount(
    "/static",
    StaticFiles(directory="app/static"),
    name="static"
)

app.mount(
    "/output",
    StaticFiles(directory="output"),
    name="output"
)


@app.get("/", response_class=HTMLResponse)
def home(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="index.html"
    )


def find_latest_output():

    output_dir = Path("output")

    trajectory_files = sorted(
        output_dir.glob("*_trajectory.csv"),
        key=lambda p: p.stat().st_mtime,
        reverse=True
    )

    if not trajectory_files:

        raise FileNotFoundError(
            "No trajectory csv found."
        )

    latest_trajectory = trajectory_files[0]

    run_name = latest_trajectory.name.replace(
        "_trajectory.csv",
        ""
    )

    return run_name


@app.post("/analyze")
def analyze_video():

    try:

        print("\n====================")
        print("RUN ROOT MAIN")
        print("====================")

        result = subprocess.run(

            [
                sys.executable,
                "main.py",
                "--adb-capture"
            ],

            capture_output=True,
            text=True

        )

        print(result.stdout)

        if result.returncode != 0:

            print(result.stderr)

            return {

                "success": False,

                "error": result.stderr

            }

        run_name = find_latest_output()

        trajectory_csv = (
            Path("output") /
            f"{run_name}_trajectory.csv"
        )

        hit_x, hit_y = read_hit_position(
            trajectory_csv
        )

        print("\n====================")
        print("WEB RESPONSE")
        print("====================")
        print(f"Run name: {run_name}")
        print(f"Hit: ({hit_x}, {hit_y})")

        return {

            "success": True,

            "hit_x": hit_x,

            "hit_y": hit_y,

            "video_name":
                f"{run_name}.mp4",

            "trajectory_image":
                f"/output/{run_name}_trajectory.png",

            "board_image":
                f"/output/{run_name}_board.png",

            "preview_video":
                f"/output/{run_name}_analysis_preview.mp4"

        }

    except Exception as exc:

        print(f"[WEB ERROR] {exc}")

        return {

            "success": False,

            "error": str(exc)

        }