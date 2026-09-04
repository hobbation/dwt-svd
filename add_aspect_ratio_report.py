import csv
import os


def create_report(source_report, output_report, final_resolution):
    with open(source_report, newline="", encoding="utf-8") as source_file:
        rows = list(csv.DictReader(source_file))

    for row in rows:
        row["original_dimensions"] = row["resolution"]
        row["final_dimensions"] = final_resolution

    fieldnames = list(rows[0].keys())
    with open(output_report, "w", newline="", encoding="utf-8") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    project_root = os.path.dirname(__file__)
    report_dir = os.path.join(project_root, "media", "reports")
    create_report(
        os.path.join(report_dir, "sample_comparison_report_with_audio.csv"),
        os.path.join(report_dir, "sample_comparison_report_with_audio_dimensions.csv"),
        "640x480",
    )
    create_report(
        os.path.join(report_dir, "sample_comparison_report_1280x720_with_audio.csv"),
        os.path.join(report_dir, "sample_comparison_report_1280x720_with_audio_dimensions.csv"),
        "1280x720",
    )
    print("Aspect-ratio reports created")


if __name__ == "__main__":
    main()