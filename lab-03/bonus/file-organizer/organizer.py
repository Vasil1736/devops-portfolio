
import argparse
import shutil
from pathlib import Path

CATEGORIES = {
    "Documents": [".doc", ".docx", ".pdf", ".txt", ".odt", ".rtf"],
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg"],
    "Videos": [".mp4", ".avi", ".mkv", ".mov", ".wmv"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz"]
}


def get_category(extension):
    extension = extension.lower()

    for category, extensions in CATEGORIES.items():
        if extension in extensions:
            return category

    return None


def organize_files(directory, dry_run):
    directory = Path(directory)
    processed = 0

    for file_path in directory.iterdir():
        if not file_path.is_file():
            continue

        category = get_category(file_path.suffix)

        if category is None:
            continue

        destination_dir = directory / category
        destination = destination_dir / file_path.name

        if dry_run:
            print(f"[DRY RUN] {file_path.name} -> {category}")
            processed += 1
            continue

        destination_dir.mkdir(exist_ok=True)

        if destination.exists():
            print(f"Skipped: {file_path.name}")
            continue

        shutil.move(str(file_path), str(destination))
        print(f"Moved: {file_path.name} -> {category}")
        processed += 1

    print(f"\nFiles processed: {processed}")


def main():
    parser = argparse.ArgumentParser(description="File Organizer")

    parser.add_argument("--dir", default=".", help="Directory to organize")
    parser.add_argument("--dry-run", action="store_true",
                        help="Preview without moving files")

    args = parser.parse_args()

    directory = Path(args.dir).resolve()

    if not directory.is_dir():
        parser.error("Directory does not exist")

    print("FILE ORGANIZER")
    print("==============================")
    print("Directory:", directory)

    if args.dry_run:
        print("Mode: DRY RUN")
    else:
        print("Mode: ORGANIZE")

    organize_files(directory, args.dry_run)


if __name__ == "__main__":
    main()
