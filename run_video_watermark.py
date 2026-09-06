import os
import math
import cv2
import numpy as np
import pywt

# Helper functions
def psnr(img1, img2):
    mse = np.mean((img1.astype(np.float64) - img2.astype(np.float64)) ** 2)
    if mse == 0:
        return float('inf')
    PIXEL_MAX = 255.0
    return 10 * math.log10((PIXEL_MAX ** 2) / mse)

def normalized_correlation(w1, w2):
    a = w1.flatten().astype(np.float64)
    b = w2.flatten().astype(np.float64)
    if np.all(a == 0) or np.all(b == 0):
        return 0.0
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))

def randomized_svd(matrix, rank=128, seed=0):
    rank = min(rank, matrix.shape[0], matrix.shape[1])
    random_state = np.random.default_rng(seed)
    random_basis = random_state.standard_normal((matrix.shape[1], rank + 8))
    basis, _ = np.linalg.qr(matrix @ random_basis, mode='reduced')
    reduced_matrix = basis.T @ matrix
    left_reduced, singular_values, right_vectors = np.linalg.svd(reduced_matrix, full_matrices=False)
    return basis @ left_reduced[:, :rank], singular_values[:rank], right_vectors[:rank, :]


def embed_watermark_frame(
    color_frame,
    watermark_gray,
    alpha=0.05,
    wavelet='haar',
    svd_rank=128,
    level=1,
    subband='LL',
):
    # Convert to YCrCb and extract Y channel
    ycrcb = cv2.cvtColor(color_frame, cv2.COLOR_BGR2YCrCb)
    y_channel, cr, cb = cv2.split(ycrcb)

    # Decompose the luminance channel and select the requested coefficient band.
    coefficients = pywt.wavedec2(y_channel.astype(np.float64), wavelet, level=level)
    approximation, detail_coefficients = coefficients[0], coefficients[1:]
    if subband == 'LL':
        sub = approximation
    elif subband in ('LH', 'HL', 'HH'):
        sub = detail_coefficients[0][{'LH': 0, 'HL': 1, 'HH': 2}[subband]]
    else:
        raise ValueError("subband must be one of: LL, LH, HL, HH")

    # Ensure watermark matches subband size
    wm_resized = cv2.resize(watermark_gray, (sub.shape[1], sub.shape[0]), interpolation=cv2.INTER_LINEAR)

    # SVD on chosen subband
    rank = min(svd_rank, sub.shape[0], sub.shape[1], wm_resized.shape[0], wm_resized.shape[1])
    U_sub, S_sub, Vt_sub = randomized_svd(sub, rank=rank)

    # SVD on watermark
    U_wm, S_wm, Vt_wm = randomized_svd(wm_resized.astype(np.float64), rank=rank)

    # Embed: modify singular values of the subband
    S_sub_mod = S_sub + alpha * S_wm

    # Reconstruct modified subband
    sub_mod = sub + U_sub @ np.diag(alpha * S_wm) @ Vt_sub

    if subband == 'LL':
        coefficients[0] = sub_mod
    else:
        details = list(coefficients[1])
        details[{'LH': 0, 'HL': 1, 'HH': 2}[subband]] = sub_mod
        coefficients[1] = tuple(details)

    # Inverse DWT to get the modified Y channel.
    y_mod = pywt.waverec2(coefficients, wavelet)
    y_mod = y_mod[:y_channel.shape[0], :y_channel.shape[1]]
    y_mod = np.clip(y_mod, 0, 255).astype(np.uint8)

    # Merge back and convert to BGR
    ycrcb_mod = cv2.merge((y_mod, cr, cb))
    color_mod = cv2.cvtColor(ycrcb_mod, cv2.COLOR_YCrCb2BGR)

    return color_mod, S_sub, S_sub_mod, U_wm, Vt_wm


def main():
    project_root = os.path.dirname(__file__)
    media_dir = os.path.join(project_root, 'media')
    input_dir = os.path.join(media_dir, 'input')
    output_dir = os.path.join(media_dir, 'output')
    os.makedirs(input_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)

    video_path = os.path.join(input_dir, 'test2.mp4')
    watermark_path = os.path.join(input_dir, 'watermark.png')
    output_video_path = os.path.join(output_dir, 'watermarked_video.mp4')
    outputs_dir = os.path.join(output_dir, 'frames')
    os.makedirs(outputs_dir, exist_ok=True)

    alpha = 0.05
    wavelet = 'haar'

    # Read watermark
    wm = cv2.imread(watermark_path, cv2.IMREAD_GRAYSCALE)
    if wm is None:
        raise SystemExit(f'Could not read watermark: {watermark_path}')

    # SVD of watermark at its native size (we'll use U and Vt for reconstruction)
    U_wm_full, S_wm_full, Vt_wm_full = np.linalg.svd(wm.astype(np.float64), full_matrices=False)

    # Ensure input files exist in the organized media/input directory
    if not os.path.exists(video_path):
        raise SystemExit(f'Missing input video: {video_path}. Copy it into media/input/ first.')
    if not os.path.exists(watermark_path):
        raise SystemExit(f'Missing watermark: {watermark_path}. Copy it into media/input/ first.')

    # Open video
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise SystemExit(f'Could not open video: {video_path}')

    fps = int(cap.get(cv2.CAP_PROP_FPS) or 25)
    frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 640)
    frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 480)
    target_size = (640, 480)

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    writer = cv2.VideoWriter(output_video_path, fourcc, fps, target_size)

    psnr_list = []
    nc_list = []
    idx = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        idx += 1
        resized_frame = cv2.resize(frame, target_size)

        # embed
        wm_frame, S_orig, S_mod, U_wm, Vt_wm = embed_watermark_frame(resized_frame, wm, alpha=alpha, wavelet=wavelet)
        writer.write(wm_frame)

        # compute PSNR
        y_orig = cv2.cvtColor(resized_frame, cv2.COLOR_BGR2YCrCb)[:, :, 0]
        y_wm = cv2.cvtColor(wm_frame, cv2.COLOR_BGR2YCrCb)[:, :, 0]
        psnr_val = psnr(y_orig, y_wm)
        psnr_list.append(psnr_val)

        # extraction (non-blind)
        LL_o, _ = pywt.dwt2(y_orig, wavelet)
        LL_r, _ = pywt.dwt2(y_wm, wavelet)
        sub_o = LL_o
        sub_r = LL_r
        Uo, So, Vto = np.linalg.svd(sub_o, full_matrices=False)
        Ur, Sr, Vtr = np.linalg.svd(sub_r, full_matrices=False)

        S_rec = (Sr - So) / (alpha + 1e-12)
        min_len = min(len(S_rec), len(S_wm_full))
        S_rec_trunc = S_rec[:min_len]
        W_rec = np.dot(U_wm_full[:, :min_len], np.dot(np.diag(S_rec_trunc), Vt_wm_full[:min_len, :]))
        W_rec_norm = 255 * (W_rec - W_rec.min()) / (W_rec.max() - W_rec.min() + 1e-9)
        W_rec_uint8 = np.clip(W_rec_norm, 0, 255).astype(np.uint8)

        wm_resized_for_nc = cv2.resize(wm, (W_rec_uint8.shape[1], W_rec_uint8.shape[0]))
        nc_val = normalized_correlation(wm_resized_for_nc.astype(np.float64), W_rec_uint8.astype(np.float64))
        nc_list.append(nc_val)

        if idx in (1, 5):
            cv2.imwrite(os.path.join(outputs_dir, f'orig_frame_{idx}.png'), y_orig)
            cv2.imwrite(os.path.join(outputs_dir, f'wm_frame_{idx}.png'), y_wm)
            cv2.imwrite(os.path.join(outputs_dir, f'extracted_wm_{idx}.png'), W_rec_uint8)

        if idx % 50 == 0:
            print(f'Processed {idx} frames — PSNR={psnr_val:.2f} dB, NC={nc_val:.4f}')

    cap.release()
    writer.release()

    print('Done. Processed frames:', idx)
    print('Watermarked video saved to', output_video_path)
    print('Average PSNR (Y):', np.mean(psnr_list) if psnr_list else 0)
    print('Average NC:', np.mean(nc_list) if nc_list else 0)


if __name__ == '__main__':
    main()
