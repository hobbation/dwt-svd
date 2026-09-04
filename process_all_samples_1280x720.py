import process_all_samples as batch


batch.TARGET_SIZE = (1280, 720)
batch.METRIC_STRIDE = 10


def main():
    original_process_video = batch.process_video
    original_output_report = batch.os.path.join

    project_root = batch.os.path.dirname(__file__)
    sample_dir = batch.os.path.join(project_root, "sample")
    input_dir = batch.os.path.join(project_root, "media", "input")
    watermarked_dir = batch.os.path.join(
        project_root, "media", "output_1280x720_with_audio", "watermarked"
    )
    removed_dir = batch.os.path.join(
        project_root, "media", "removed_watermark_1280x720_with_audio"
    )
    report_dir = batch.os.path.join(project_root, "media", "reports")
    for directory in (input_dir, watermarked_dir, removed_dir, report_dir):
        batch.os.makedirs(directory, exist_ok=True)

    watermark_path = batch.os.path.join(input_dir, "watermark.png")
    sample_watermark_path = batch.os.path.join(sample_dir, "watermark.png")
    if not batch.os.path.exists(watermark_path):
        batch.shutil.copy2(sample_watermark_path, watermark_path)
    watermark = batch.cv2.imread(watermark_path, batch.cv2.IMREAD_GRAYSCALE)
    if watermark is None:
        raise SystemExit(f"Could not read watermark: {watermark_path}")

    report_rows = []
    for sample_path in sorted(batch.os.listdir(sample_dir)):
        if not sample_path.lower().endswith((".mp4", ".avi", ".mov", ".mkv")):
            continue
        source_path = batch.os.path.join(sample_dir, sample_path)
        batch.shutil.copy2(source_path, batch.os.path.join(input_dir, sample_path))
        sample_name = batch.os.path.splitext(sample_path)[0]
        watermarked_path = batch.os.path.join(
            watermarked_dir, f"{sample_name}_watermarked_1280x720.mp4"
        )
        removed_path = batch.os.path.join(
            removed_dir, f"{sample_name}_watermark_removed_1280x720.mp4"
        )
        print(f"Processing {sample_path} at 1280x720...")
        metrics = original_process_video(source_path, watermark, watermarked_path, removed_path)
        row = {"sample": sample_path, **batch.video_properties(source_path), **metrics}
        row["watermarked_file_size_mb"] = batch.video_properties(watermarked_path)["file_size_mb"]
        row["restored_file_size_mb"] = batch.video_properties(removed_path)["file_size_mb"]
        report_rows.append(row)

    for row in report_rows:
        row["final_aspect_ratio"] = batch.video_properties(
            batch.os.path.join(
                watermarked_dir,
                f"{batch.os.path.splitext(row['sample'])[0]}_watermarked_1280x720.mp4",
            )
        )["aspect_ratio"]

    report_path = original_output_report(report_dir, "sample_comparison_report_1280x720_with_audio.csv")
    with open(report_path, "w", newline="", encoding="utf-8") as report_file:
        writer = batch.csv.DictWriter(report_file, fieldnames=report_rows[0].keys())
        writer.writeheader()
        writer.writerows(report_rows)
    print(f"Processed {len(report_rows)} samples")
    print("Comparison report saved to", report_path)


if __name__ == "__main__":
    main()