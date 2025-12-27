import argparse
from pathlib import Path
from requests import Session
from vintage_synth_scraper.vintage_synth_scraper import scrape_vintage_synths
from vintage_synth_scraper.synth_db_scraper import scrape_synth_db
from vintage_synth_scraper.utils import write_data_to_json
from transformations.transform import transform_and_write

session = Session()


def arg_parser():
    parser = argparse.ArgumentParser(
        prog="Vintage Synth Scraper",
    )
    parser.add_argument(
        "-vs",
        "--vintage_synth",
        action="store_true",
        default=False,
        help="Flag to only scrape Vintage Synth Site",
        required=False,
    )
    parser.add_argument(
        "-sd",
        "--synth_db",
        action="store_true",
        default=False,
        help="Flag to only scrape Synth DB Site",
        required=False,
    )
    parser.add_argument(
        "-t",
        "--transform",
        help="Transform and clean both datasets into a single file",
        action="store_true",
        default=True,
    )

    args = parser.parse_args()
    return args


def main():
    args = arg_parser()
    data_path = Path.cwd() / "data"
    data_path.mkdir(exist_ok=True)
    if args.vintage_synth or args.synth_db:
        which_site = "vintage_synth" if args.vintage_synth else "synth_db"
        data = (
            scrape_vintage_synths(session=session)
            if which_site == "vintage_synth"
            else scrape_synth_db(session=session)
        )
        write_data_to_json(file_path=f"{data_path}/{which_site}.json", data=data)
    else:
        vs_data = scrape_vintage_synths(session=session)
        write_data_to_json(file_path=f"{data_path}/vintage_synth.json", data=vs_data)
        synth_db_data = scrape_synth_db(session=session)
        write_data_to_json(file_path=f"{data_path}/synth_db.json", data=synth_db_data)
        if args.transform:
            transform_and_write()


if __name__ == "__main__":
    main()
