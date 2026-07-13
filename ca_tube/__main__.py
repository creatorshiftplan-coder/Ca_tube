"""CLI: python -m ca_tube <command>

  run                 run all remaining stages for today (resumes where it left off)
  run --from STAGE    force rerun starting at STAGE
  run --until STAGE   stop after STAGE (e.g. preview without uploading)
  status              show which stages are done for the day
  stages              list stage names in order

Every command takes --date YYYY-MM-DD (default: today).
"""

import argparse
from datetime import date

from . import pipeline


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="python -m ca_tube",
        description="Daily current-affairs reel pipeline: "
                    "Google Sheet -> LLM script -> Telegram approval -> "
                    "TTS -> slides -> ffmpeg -> Telegram approval -> YouTube.",
    )
    parser.add_argument("command", choices=["run", "status", "stages"])
    parser.add_argument("--date", default=date.today().isoformat(),
                        help="target day, YYYY-MM-DD (default: today)")
    parser.add_argument("--from", dest="start_from", metavar="STAGE",
                        help="force rerun starting at this stage")
    parser.add_argument("--until", dest="stop_after", metavar="STAGE",
                        help="stop after this stage")
    args = parser.parse_args()

    if args.command == "run":
        pipeline.run(args.date, args.start_from, args.stop_after)
    elif args.command == "status":
        pipeline.status(args.date)
    elif args.command == "stages":
        print(" -> ".join(pipeline.STAGES))


if __name__ == "__main__":
    main()
