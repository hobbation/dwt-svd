import argparse
import csv
import os
import subprocess
from datetime import date


VIDEO_SOURCES = {
    "sintel_trailer": "https://media.w3.org/2010/05/sintel/trailer.mp4",
    "bunny_trailer": "https://media.w3.org/2010/05/bunny/trailer.mp4",
}
IMAGE_SOURCES = {
    "fronalpstock_big": "https://upload.wikimedia.org/wikipedia/commons/3/3f/Fronalpstock_big.jpg",
    "transparency_demo": "https://upload.wikimedia.org/wikipedia/commons/4/47/PNG_transparency_demonstration_1.png",
    "javascript_logo": "https://upload.wikimedia.org/wikipedia/commons/6/6a/JavaScript-logo.png",
}
CODECS = {"h264": "libx264", "h265": "libx265", "mpeg4": "mpeg4"}
BITRATES = ("500k", "1500k", "3000k")
FRAME_RATES = (15, 30)


def run(command):
    subprocess.run(command, check=True)


def create_variants(root):
    source_dir = os.path.join(root, "videos", "source")
    variant_dir = os.path.join(root, "videos", "variants")
    streaming_dir = os.path.join(root, "videos", "streaming")
    os.makedirs(variant_dir, exist_ok=True)
    os.makedirs(streaming_dir, exist_ok=True)
    rows = [
        {
            "kind": "video_source",
            "source": source_name,
            "codec": "source",
            "bitrate": "source",
            "frame_rate": "source",
            "streaming_profile": "source",
            "path": os.path.join(source_dir, f"{source_name}.mp4"),
            "source_url": source_url,
        }
        for source_name, source_url in VIDEO_SOURCES.items()
    ]
    rows.extend(
        {
            "kind": "host_image_source",
            "source": image_name,
            "codec": "n/a",
            "bitrate": "n/a",
            "frame_rate": "n/a",
            "streaming_profile": "n/a",
            "path": os.path.join(root, "images", "hosts", f"{image_name}.jpg" if image_name == "fronalpstock_big" else f"{image_name}.png"),
            "source_url": source_url,
        }
        for image_name, source_url in IMAGE_SOURCES.items()
        if image_name != "javascript_logo"
    )
    rows.extend([
        {
            "kind": "watermark_source",
            "source": "javascript_logo",
            "codec": "n/a",
            "bitrate": "n/a",
            "frame_rate": "n/a",
            "streaming_profile": "n/a",
            "path": os.path.join(root, "images", "watermarks", "javascript_logo.png"),
            "source_url": IMAGE_SOURCES["javascript_logo"],
        },
        {
            "kind": "watermark_source",
            "source": "project_watermark",
            "codec": "n/a",
            "bitrate": "n/a",
            "frame_rate": "n/a",
            "streaming_profile": "n/a",
            "path": os.path.join(root, "images", "watermarks", "project_watermark.png"),
            "source_url": "local:sample/watermark.png",
        },
    ])
    for source_name in VIDEO_SOURCES:
        source_path = os.path.join(source_dir, f"{source_name}.mp4")
        for codec_name, codec in CODECS.items():
            for bitrate in BITRATES:
                for frame_rate in FRAME_RATES:
                    variant_name = f"{source_name}_{codec_name}_{bitrate}_{frame_rate}fps.mp4"
                    output_path = os.path.join(variant_dir, variant_name)
                    run([
                        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", source_path,
                        "-an", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:v", codec, "-b:v", bitrate, "-r", str(frame_rate),
                        "-pix_fmt", "yuv420p", output_path,
                    ])
                    rows.append({
                        "kind": "video_variant",
                        "source": source_name,
                        "codec": codec_name,
                        "bitrate": bitrate,
                        "frame_rate": frame_rate,
                        "streaming_profile": "file",
                        "path": output_path,
                        "source_url": VIDEO_SOURCES[source_name],
                    })
        stream_name = f"{source_name}_h264_1500k_30fps"
        stream_dir = os.path.join(streaming_dir, stream_name)
        os.makedirs(stream_dir, exist_ok=True)
        playlist = os.path.join(stream_dir, "playlist.m3u8")
        run([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", source_path,
            "-an", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:v", "libx264", "-b:v", "1500k", "-r", "30", "-g", "60",
            "-sc_threshold", "0", "-f", "hls", "-hls_time", "2", "-hls_list_size", "0",
            "-hls_segment_filename", os.path.join(stream_dir, "segment_%03d.ts"), playlist,
        ])
        rows.append({
            "kind": "streaming_variant",
            "source": source_name,
            "codec": "h264",
            "bitrate": "1500k",
            "frame_rate": 30,
            "streaming_profile": "hls_2_second_segments",
            "path": playlist,
            "source_url": VIDEO_SOURCES[source_name],
        })
    manifest_path = os.path.join(root, "dataset_manifest.csv")
    with open(manifest_path, "w", newline="", encoding="utf-8") as manifest_file:
        writer = csv.DictWriter(manifest_file, fieldnames=("kind", "source", "codec", "bitrate", "frame_rate", "streaming_profile", "path", "source_url"))
        writer.writeheader()
        writer.writerows(rows)
    return manifest_path, len(rows)


def main():
    parser = argparse.ArgumentParser(description="Create reproducible internet video codec and streaming variants.")
    parser.add_argument("--root", default=os.path.join("media", "internet_samples"))
    args = parser.parse_args()
    manifest_path, count = create_variants(args.root)
    print(f"Created {count} video variants")
    print(f"Manifest: {manifest_path}")
    print(f"Retrieved: {date.today().isoformat()}")
    print(f"Image sources: {len(IMAGE_SOURCES)}; video sources: {len(VIDEO_SOURCES)}")


if __name__ == "__main__":
    main()
