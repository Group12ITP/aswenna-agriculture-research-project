import React, { useState, useRef, useEffect } from 'react';
import { so2Api } from '../api/so2Api';
import ConfidenceGauge from './charts/ConfidenceGauge';
import { useT } from '../i18n/LanguageContext';
import en from '../i18n/en';

function formatQualityFallback(key, vars = {}) {
  let text = en[key] || '';
  for (const [k, v] of Object.entries(vars)) {
    text = text.replace(new RegExp(`\\{${k}\\}`, 'g'), String(v));
  }
  return text;
}

/**
 * Named constants for client-side image quality checks (from synthetic degradation, warning only).
 * Short side >= 200 px, mean gray between 79.2 and 173.2,
 * and Laplacian variance on a 256 px grayscale copy >= 508.73.
 */
export const QUALITY_THRESHOLDS = {
  MIN_SHORT_SIDE: 200,
  MIN_MEAN_GRAY: 79.2,
  MAX_MEAN_GRAY: 173.2,
  MIN_LAPLACIAN_VARIANCE: 508.73,
};

/**
 * Downscale image in browser using canvas before upload.
 * Constrains longest side to maxDimension (1024 px) and sets JPEG quality (0.9),
 * ensuring phone photos stay under 5 MB.
 * Never stores the image anywhere (in-memory only).
 */
export function downscaleImage(file, maxDimension = 1024, quality = 0.9) {
  return new Promise((resolve) => {
    if (typeof window === 'undefined' || typeof document === 'undefined') {
      return resolve(file);
    }

    const img = new Image();
    const objectUrl = URL.createObjectURL(file);

    img.onload = () => {
      URL.revokeObjectURL(objectUrl);
      let { width, height } = img;
      if (width > maxDimension || height > maxDimension) {
        if (width > height) {
          height = Math.round((height * maxDimension) / width);
          width = maxDimension;
        } else {
          width = Math.round((width * maxDimension) / height);
          height = maxDimension;
        }
      }

      const canvas = document.createElement('canvas');
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext('2d');
      if (!ctx) {
        return resolve(file);
      }
      ctx.drawImage(img, 0, 0, width, height);

      canvas.toBlob(
        (blob) => {
          if (!blob) {
            return resolve(file);
          }
          const baseName = file.name ? file.name.replace(/\.[^/.]+$/, '') : 'leaf';
          const downscaledFile = new File([blob], `${baseName}.jpg`, {
            type: 'image/jpeg',
            lastModified: Date.now(),
          });
          resolve(downscaledFile);
        },
        'image/jpeg',
        quality
      );
    };

    img.onerror = () => {
      URL.revokeObjectURL(objectUrl);
      resolve(file);
    };

    img.src = objectUrl;
  });
}

/**
 * Client-side quality check:
 * 1. Short side >= MIN_SHORT_SIDE (300 px)
 * 2. Mean gray level between MIN_MEAN_GRAY (40) and MAX_MEAN_GRAY (220)
 * 3. Blur detection via variance of Laplacian on 256 px gray copy >= MIN_LAPLACIAN_VARIANCE (50)
 */
export function checkImageQuality(file, t = null) {
  return new Promise((resolve) => {
    if (typeof window === 'undefined' || typeof document === 'undefined') {
      return resolve({ ok: true });
    }

    const img = new Image();
    const objectUrl = URL.createObjectURL(file);

    img.onload = () => {
      URL.revokeObjectURL(objectUrl);
      const width = img.naturalWidth || img.width;
      const height = img.naturalHeight || img.height;
      const shortSide = Math.min(width, height);

      if (shortSide < QUALITY_THRESHOLDS.MIN_SHORT_SIDE) {
        return resolve({
          ok: false,
          error: (t || formatQualityFallback)('leaf.err_res_too_low', {
            width,
            height,
            shortSide: QUALITY_THRESHOLDS.MIN_SHORT_SIDE,
          }),
        });
      }

      const canvas = document.createElement('canvas');
      canvas.width = 256;
      canvas.height = 256;
      const ctx = canvas.getContext('2d');
      if (!ctx) {
        return resolve({ ok: true });
      }

      ctx.drawImage(img, 0, 0, 256, 256);
      const imgData = ctx.getImageData(0, 0, 256, 256);
      const data = imgData.data;

      const gray = new Float32Array(256 * 256);
      let sumGray = 0;
      for (let i = 0; i < data.length; i += 4) {
        const g = 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2];
        gray[i / 4] = g;
        sumGray += g;
      }

      const meanGray = sumGray / (256 * 256);
      if (meanGray < QUALITY_THRESHOLDS.MIN_MEAN_GRAY) {
        return resolve({
          ok: false,
          error: (t || formatQualityFallback)('leaf.err_too_dark', {
            brightness: Math.round(meanGray),
            min: QUALITY_THRESHOLDS.MIN_MEAN_GRAY,
          }),
        });
      }
      if (meanGray > QUALITY_THRESHOLDS.MAX_MEAN_GRAY) {
        return resolve({
          ok: false,
          error: (t || formatQualityFallback)('leaf.err_too_bright', {
            brightness: Math.round(meanGray),
            max: QUALITY_THRESHOLDS.MAX_MEAN_GRAY,
          }),
        });
      }

      let sumLap = 0;
      let sumLapSq = 0;
      let count = 0;
      for (let y = 1; y < 255; y++) {
        for (let x = 1; x < 255; x++) {
          const idx = y * 256 + x;
          const lap =
            gray[idx - 256] +
            gray[idx + 256] +
            gray[idx - 1] +
            gray[idx + 1] -
            4 * gray[idx];
          sumLap += lap;
          sumLapSq += lap * lap;
          count++;
        }
      }
      const meanLap = sumLap / count;
      const lapVariance = sumLapSq / count - meanLap * meanLap;

      if (lapVariance < QUALITY_THRESHOLDS.MIN_LAPLACIAN_VARIANCE) {
        return resolve({
          ok: false,
          error: (t || formatQualityFallback)('leaf.err_blurry', {
            score: Math.round(lapVariance),
            min: QUALITY_THRESHOLDS.MIN_LAPLACIAN_VARIANCE,
          }),
        });
      }

      resolve({ ok: true, width, height, meanGray, lapVariance });
    };

    img.onerror = () => {
      URL.revokeObjectURL(objectUrl);
      resolve({
        ok: false,
        error: t ? t('leaf.err_decode_failed') : 'Could not load or decode image for quality verification.',
      });
    };

    img.src = objectUrl;
  });
}

export default function LeafCheckCard({ crop = 'Paddy' }) {
  const { t } = useT();
  const normCrop = (crop || '').trim().toLowerCase();
  const isPaddy = normCrop === 'paddy';
  const isCassava = normCrop === 'cassava' || normCrop === 'manioc';
  const isTomato = normCrop === 'tomato';
  const isSupported = isPaddy || isCassava || isTomato;
  const isExperimental = isCassava || isTomato;
  const cropDisplayName = isPaddy ? 'Paddy' : isCassava ? 'Cassava (Manioc)' : isTomato ? 'Tomato' : crop;

  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [qualityError, setQualityError] = useState(null);

  // Webcam states
  const [isWebcamActive, setIsWebcamActive] = useState(false);
  const [webcamError, setWebcamError] = useState(null);

  const fileInputRef = useRef(null);
  const cameraInputRef = useRef(null);
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const analysisRef = useRef(null);
  const selectionRef = useRef(0);

  // Never show a prediction from the previously selected crop or photo.
  useEffect(() => {
    selectionRef.current += 1;
    analysisRef.current?.abort();
    setSelectedFile(null);
    setPreviewUrl(null);
    setResult(null);
    setError(null);
    setQualityError(null);
    setLoading(false);
    if (streamRef.current) streamRef.current.getTracks().forEach(track => track.stop());
    setIsWebcamActive(false);
    return () => { analysisRef.current?.abort(); selectionRef.current += 1; };
  }, [crop]);

  // Ensure webcam tracks stop on unmount
  useEffect(() => {
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
        streamRef.current = null;
      }
    };
  }, []);

  const handleProcessFile = async (file) => {
    if (!isSupported || !file) return;
    const selection = ++selectionRef.current;
    analysisRef.current?.abort();
    setLoading(false);
    setResult(null);

    const validTypes = ['image/jpeg', 'image/jpg', 'image/png'];
    const validExtensions = /\.(jpe?g|png)$/i;
    if (!validTypes.includes(file.type.toLowerCase()) && !validExtensions.test(file.name)) {
      setError(t('leaf.err_unsupported_format'));
      setSelectedFile(null);
      setPreviewUrl(null);
      setQualityError(null);
      return;
    }

    setError(null);
    setResult(null);

    // Create preview
    const reader = new FileReader();
    reader.onload = () => {
      if (selection === selectionRef.current) setPreviewUrl(reader.result);
    };
    reader.readAsDataURL(file);

    // Browser-side quality check
    const quality = await checkImageQuality(file, t);
    if (selection !== selectionRef.current) return;
    if (!quality.ok) {
      setQualityError(quality.error);
      setSelectedFile(file);
      return;
    }

    setQualityError(null);
    setSelectedFile(file);
  };

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (file) {
      handleProcessFile(file);
    }
  };

  const startWebcam = async () => {
    if (!isSupported) return;
    setWebcamError(null);
    setError(null);
    setQualityError(null);

    if (typeof window === 'undefined' || !navigator?.mediaDevices?.getUserMedia) {
      setWebcamError(t('leaf.err_webcam_unsupported'));
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: 'environment' } },
      });
      streamRef.current = stream;
      setIsWebcamActive(true);
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        videoRef.current.play();
      }
    } catch (err) {
      console.warn('Webcam access error:', err);
      let msg = t('leaf.err_camera_access');
      if (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError') {
        msg = t('leaf.err_camera_denied');
      } else if (!window.isSecureContext) {
        msg = t('leaf.err_camera_insecure');
      }
      setWebcamError(msg);
      setIsWebcamActive(false);
    }
  };

  const stopWebcam = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    setIsWebcamActive(false);
  };

  const captureWebcamFrame = () => {
    if (!videoRef.current) return;
    const video = videoRef.current;
    const w = video.videoWidth || 640;
    const h = video.videoHeight || 480;

    const canvas = document.createElement('canvas');
    canvas.width = w;
    canvas.height = h;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.drawImage(video, 0, 0, w, h);

    canvas.toBlob(
      async (blob) => {
        stopWebcam();
        if (!blob) return;
        const file = new File([blob], `capture_${Date.now()}.jpg`, {
          type: 'image/jpeg',
          lastModified: Date.now(),
        });
        await handleProcessFile(file);
      },
      'image/jpeg',
      0.95
    );
  };

  const handleAnalyze = async (bypassQuality = false) => {
    if (!isSupported || !selectedFile) return;
    analysisRef.current?.abort();
    const controller = new AbortController();
    analysisRef.current = controller;
    const selection = selectionRef.current;

    setLoading(true);
    setError(null);
    setResult(null);

    try {
      // Re-verify quality check before sending (unless bypassing)
      if (!bypassQuality) {
        const quality = await checkImageQuality(selectedFile, t);
        if (controller.signal.aborted || selection !== selectionRef.current) return;
        if (!quality.ok) {
          setQualityError(quality.error);
          setLoading(false);
          return;
        }
      }

      // Downscale chosen image in browser before upload (canvas, longest side 1024 px, JPEG quality 0.9)
      const uploadFile = await downscaleImage(selectedFile, 1024, 0.9);
      if (controller.signal.aborted || selection !== selectionRef.current) return;

      const formData = new FormData();
      formData.append('file', uploadFile);
      formData.append('crop', crop);

      const data = await so2Api.predictDisease(formData, controller.signal);
      if (!controller.signal.aborted && selection === selectionRef.current) setResult(data);
    } catch (err) {
      if (controller.signal.aborted || selection !== selectionRef.current) return;
      const status = err.status || err.response?.status;
      const detail = String(err.data?.detail || err.message || '');
      let friendlyMessage = t('leaf.err_analyze_general');

      if (status === 503 || detail.includes('disease model not installed') || detail.includes('503')) {
        friendlyMessage = t('leaf.err_model_unavailable');
      } else if (status === 413 || detail.includes('too large') || detail.includes('413')) {
        friendlyMessage = t('leaf.err_file_too_large');
      } else if (status === 415 || detail.includes('Unsupported') || detail.includes('415')) {
        friendlyMessage = t('leaf.err_unsupported_format');
      } else if (err.message) {
        friendlyMessage = err.message;
      }
      setError(friendlyMessage);
    } finally {
      if (!controller.signal.aborted && selection === selectionRef.current) setLoading(false);
    }
  };

  const handleReset = () => {
    selectionRef.current += 1;
    analysisRef.current?.abort();
    setLoading(false);
    stopWebcam();
    setSelectedFile(null);
    setPreviewUrl(null);
    setResult(null);
    setError(null);
    setQualityError(null);
    setWebcamError(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
    if (cameraInputRef.current) cameraInputRef.current.value = '';
  };

  const handleRetake = () => {
    handleReset();
    if (cameraInputRef.current) {
      cameraInputRef.current.click();
    } else if (fileInputRef.current) {
      fileInputRef.current.click();
    }
  };

  const formatLabel = (lbl) => {
    if (!lbl) return '';
    return lbl
      .split('_')
      .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
      .join(' ');
  };

  return (
    <div className="leaf-check-card">
      {/* Header */}
      <div className="leaf-check-header">
        <div className="leaf-check-title-wrap">
          <span className="leaf-check-emblem">🍃</span>
          <div>
            <h3 className="leaf-check-title">
              {isPaddy ? t('leaf.header_paddy') : t('leaf.header_crop', { crop: cropDisplayName })}
            </h3>
            <span className="leaf-check-subtitle">
              {isPaddy
                ? t('leaf.sub_paddy')
                : t('leaf.sub_crop', { crop: cropDisplayName.toLowerCase() })}
            </span>
          </div>
        </div>

        {(selectedFile || previewUrl || isWebcamActive) && (
          <button
            type="button"
            className="leaf-check-clear-btn"
            onClick={handleReset}
          >
            {t('leaf.btn_clear')}
          </button>
        )}
      </div>

      {/* Hidden file inputs */}
      <input
        ref={fileInputRef}
        type="file"
        id="leaf-image-input"
        accept="image/jpeg,image/png"
        onChange={handleFileChange}
        disabled={!isSupported}
        style={{ display: 'none' }}
      />
      <input
        ref={cameraInputRef}
        type="file"
        id="leaf-camera-input"
        accept="image/*"
        capture="environment"
        onChange={handleFileChange}
        disabled={!isSupported}
        style={{ display: 'none' }}
      />

      <div className={`leaf-check-layout ${result && result.supported !== false ? 'has-result' : ''}`}>
        {/* Left Column: Upload, Preview, Webcam & Inline Notices */}
        <div className="leaf-check-left-col">
          {/* Merged Compact Inline Notice 1: Experimental Model Banner */}
          {isExperimental && (
            <div className="leaf-inline-notice warning">
              <span>⚠️</span>
              <span>
                <strong>{t('leaf.notice_exp_prefix', { crop: cropDisplayName })}:</strong> {isCassava
                  ? t('leaf.notice_cassava_exp')
                  : t('leaf.notice_tomato_exp')}
              </span>
            </div>
          )}

          {/* Merged Compact Inline Notice 2: Photography Hint */}
          <div className="leaf-inline-notice tip">
            <span>💡</span>
            <span>{t('leaf.tip_photography')}</span>
          </div>

          {/* Merged Compact Inline Notice 3: Webcam error */}
          {webcamError && (
            <div className="leaf-inline-notice unsupported">
              <span>⚠️</span>
              <span>{webcamError}</span>
            </div>
          )}

          {/* Merged Compact Inline Notice 4: Photo Quality Warning with Analyze Anyway and Retake */}
          {qualityError && (
            <div className="leaf-inline-notice quality">
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.65rem', width: '100%' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
                  <span>⚠️</span>
                  <span>
                    <strong>{t('leaf.warning_prefix')}</strong> {t('leaf.warning_quality_text')}
                  </span>
                </div>
                <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                  <button
                    type="button"
                    id="btn-analyze-anyway"
                    onClick={() => handleAnalyze(true)}
                    disabled={loading}
                    className="btn-leaf-action green"
                  >
                    {t('leaf.btn_analyze_anyway')}
                  </button>
                  <button
                    type="button"
                    id="btn-retake-photo"
                    onClick={handleRetake}
                    className="btn-leaf-action orange"
                  >
                    {t('leaf.btn_retake_photo')}
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Server Error Message */}
          {error && (
            <div className="leaf-inline-notice error">
              <span>⚠️</span>
              <span>{error}</span>
            </div>
          )}

          {/* Live Webcam Preview View */}
          {isWebcamActive && (
            <div style={{
              border: '1px solid var(--border-card, #e2ece5)',
              borderRadius: 'var(--radius-sm, 8px)',
              padding: '0.75rem',
              backgroundColor: '#000000',
              textAlign: 'center',
            }}>
              <video
                ref={(node) => {
                  videoRef.current = node;
                  if (node && streamRef.current && node.srcObject !== streamRef.current) {
                    node.srcObject = streamRef.current;
                    node.play().catch(() => {});
                  }
                }}
                autoPlay
                playsInline
                muted
                style={{
                  width: '100%',
                  maxHeight: '260px',
                  objectFit: 'contain',
                  borderRadius: '6px',
                  backgroundColor: '#000',
                }}
              />
              <div style={{ display: 'flex', justifyContent: 'center', gap: '0.75rem', marginTop: '0.75rem' }}>
                <button
                  type="button"
                  id="btn-capture-frame"
                  onClick={captureWebcamFrame}
                  className="btn-leaf-action green"
                  style={{ padding: '0.5rem 1.25rem', fontSize: '0.88rem' }}
                >
                  {t('leaf.btn_capture')}
                </button>
                <button
                  type="button"
                  onClick={stopWebcam}
                  style={{
                    backgroundColor: '#4a5568',
                    color: '#ffffff',
                    border: 'none',
                    borderRadius: '4px',
                    padding: '0.5rem 1rem',
                    fontWeight: 500,
                    fontSize: '0.88rem',
                    cursor: 'pointer',
                  }}
                >
                  {t('leaf.btn_cancel')}
                </button>
              </div>
            </div>
          )}

          {/* Upload & Action Buttons */}
          {!isWebcamActive && (
            <div style={{
              display: 'grid',
              gridTemplateColumns: previewUrl ? '1fr 1fr' : '1fr',
              gap: '1rem',
              alignItems: 'center',
            }}>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                {/* Click-to-upload area */}
                <label
                  htmlFor={isSupported ? "leaf-image-input" : undefined}
                  className="leaf-upload-dropzone"
                  style={{
                    cursor: !isSupported ? 'not-allowed' : 'pointer',
                    backgroundColor: !isSupported ? '#f0f4f2' : 'var(--bg-page, #f6faf7)',
                    opacity: !isSupported ? 0.65 : 1,
                  }}
                >
                  <svg width="26" height="26" fill="none" stroke={!isSupported ? '#a3b8ad' : 'var(--emerald, #00a86b)'} viewBox="0 0 24 24" style={{ marginBottom: '0.4rem' }}>
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
                  </svg>
                  <span style={{ fontSize: '0.86rem', fontWeight: 500, color: !isSupported ? 'var(--text-muted, #5e7b6e)' : 'var(--text-dark, #122e22)' }}>
                    {selectedFile ? selectedFile.name : t('leaf.choose_photo_text')}
                  </span>
                  <span style={{ fontSize: '0.74rem', color: 'var(--text-muted, #5e7b6e)', marginTop: '0.15rem' }}>
                    {t('leaf.auto_downscaled_sub')}
                  </span>
                </label>

                {/* Camera / Webcam Action Buttons */}
                <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
                  <button
                    type="button"
                    id="btn-take-photo"
                    onClick={() => cameraInputRef.current?.click()}
                    disabled={!isSupported}
                    style={{
                      flex: 1,
                      display: 'inline-flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: '0.4rem',
                      padding: '0.45rem 0.8rem',
                      backgroundColor: !isSupported ? '#e2ece5' : '#ffffff',
                      border: '1px solid var(--border-card, #e2ece5)',
                      borderRadius: '6px',
                      fontSize: '0.8rem',
                      fontWeight: 500,
                      color: !isSupported ? '#a3b8ad' : 'var(--text-dark, #122e22)',
                      cursor: !isSupported ? 'not-allowed' : 'pointer',
                    }}
                  >
                    <span>📷</span> {t('leaf.btn_take_photo')}
                  </button>

                  <button
                    type="button"
                    id="btn-use-webcam"
                    onClick={startWebcam}
                    disabled={!isSupported}
                    style={{
                      flex: 1,
                      display: 'inline-flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: '0.4rem',
                      padding: '0.45rem 0.8rem',
                      backgroundColor: !isSupported ? '#e2ece5' : '#ffffff',
                      border: '1px solid var(--border-card, #e2ece5)',
                      borderRadius: '6px',
                      fontSize: '0.8rem',
                      fontWeight: 500,
                      color: !isSupported ? '#a3b8ad' : 'var(--text-dark, #122e22)',
                      cursor: !isSupported ? 'not-allowed' : 'pointer',
                    }}
                  >
                    <span>🎥</span> {t('leaf.btn_use_webcam')}
                  </button>
                </div>
              </div>

              {previewUrl && (
                <div style={{
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  justifyContent: 'center',
                  border: '1px solid var(--border-card, #e2ece5)',
                  borderRadius: 'var(--radius-sm, 8px)',
                  padding: '0.5rem',
                  backgroundColor: '#ffffff',
                  height: '160px',
                  overflow: 'hidden',
                }}>
                  <img
                    src={previewUrl}
                    alt={t('leaf.alt_preview')}
                    style={{
                      maxWidth: '100%',
                      maxHeight: '140px',
                      objectFit: 'contain',
                      borderRadius: '6px',
                    }}
                  />
                </div>
              )}
            </div>
          )}

          {/* Main Analyze Button */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginTop: '0.25rem', flexWrap: 'wrap' }}>
            <button
              type="button"
              id="btn-analyze-leaf"
              onClick={() => handleAnalyze(false)}
              disabled={!isSupported || !selectedFile || loading}
              className={`btn-leaf-primary ${!isSupported || !selectedFile || loading ? 'disabled' : 'enabled'}`}
            >
              {loading ? (
                <>
                  <span className="spinner-border" style={{ width: '16px', height: '16px', borderWidth: '2px' }} />
                  {t('leaf.btn_analyzing')}
                </>
              ) : (
                t('leaf.btn_analyze')
              )}
            </button>

            {!isSupported && (
              <span style={{ fontSize: '0.84rem', color: '#c05621', fontWeight: 500 }}>
                {t('leaf.unsupported_crop_notice')}
              </span>
            )}
          </div>
        </div>

        {/* Right Column: Unsupported Warning or Result Details */}
        {result && (
          <div className="leaf-check-right-col">
            {/* Unsupported Crop Result */}
            {result.supported === false && (
              <div className="leaf-inline-notice unsupported">
                <strong>{t('leaf.unsupported_crop_label')}</strong> {result.message || t('leaf.unsupported_crop_fallback', { crop })}
              </div>
            )}

            {/* Supported Result Details */}
            {result.supported !== false && (
              <div className="leaf-result-box">
                {/* Distinct Match / Not Sure State */}
                {!result.accepted ? (
                  <div style={{
                    padding: '0.85rem 1rem',
                    borderRadius: 'var(--radius-sm, 8px)',
                    backgroundColor: '#fffaf0',
                    border: '1px solid #fbd38d',
                  }}>
                    <div style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '0.5rem',
                      fontWeight: 600,
                      fontSize: '0.92rem',
                      marginBottom: '0.35rem',
                      color: '#c05621',
                    }}>
                      <span style={{ fontSize: '1.1rem' }}>⚠️</span>
                      <span>{t('leaf.status_not_sure')}</span>
                    </div>
                    <div style={{ fontSize: '0.85rem', color: '#7b341e' }}>
                      {result.message}
                    </div>
                  </div>
                ) : (
                  <div style={{
                    padding: '0.75rem 1rem',
                    borderRadius: 'var(--radius-sm, 8px)',
                    backgroundColor: 'var(--emerald-light, #eaf6ef)',
                    border: '1px solid var(--emerald-border, #c8e7d4)',
                    color: 'var(--emerald-dark, #008a57)',
                    fontSize: '0.88rem',
                    fontWeight: 500,
                    display: 'flex',
                    alignItems: 'center',
                    gap: '0.5rem',
                  }}>
                    <span>✓</span>
                    <span>{result.message}</span>
                  </div>
                )}

                {/* Confidence Gauge with Decision Threshold & Probability Bars */}
                <ConfidenceGauge result={result} />

                {/* Advice Panel */}
                {result.accepted && result.advice && (
                  (result.advice.status === 'app note, not agronomic advice' || result.advice_status === 'app note, not agronomic advice') ? (
                    <div style={{
                      border: '1px solid #bbf7d0',
                      borderRadius: 'var(--radius-sm, 8px)',
                      backgroundColor: '#f6fbf8',
                      padding: '1rem',
                    }}>
                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.5rem' }}>
                        <h4 style={{ margin: 0, fontSize: '1rem', fontWeight: 700, color: 'var(--text-dark, #122e22)' }}>
                          {result.advice.display_name || t('leaf.normal_healthy')}
                        </h4>
                        <span style={{
                          fontSize: '0.74rem',
                          fontWeight: 600,
                          textTransform: 'uppercase',
                          padding: '0.2rem 0.5rem',
                          borderRadius: '4px',
                          backgroundColor: '#dcfce7',
                          color: '#15803d',
                        }}>
                          {result.advice.kind || 'healthy'}
                        </span>
                      </div>
                      <div style={{ fontSize: '0.85rem', color: 'var(--text-dark, #122e22)', marginBottom: '0.75rem', lineHeight: 1.45 }}>
                        {result.advice.summary}
                      </div>
                      {result.advice.when_to_get_help && (
                        <div style={{ fontSize: '0.82rem', color: 'var(--text-dark, #122e22)', marginBottom: '0.75rem', lineHeight: 1.4 }}>
                          <strong>{t('leaf.label_when_to_help')}</strong> {result.advice.when_to_get_help}
                        </div>
                      )}
                      <div style={{
                        marginTop: '0.5rem',
                        padding: '0.5rem 0.75rem',
                        borderRadius: '4px',
                        backgroundColor: '#f1f5f9',
                        fontSize: '0.75rem',
                        color: 'var(--text-muted, #5e7b6e)',
                        fontStyle: 'italic',
                      }}>
                        {t('leaf.label_status')} {result.advice_status || result.advice.status || 'app note, not agronomic advice'}
                      </div>
                    </div>
                  ) : (result.advice.status === 'no guidance source found' || result.advice_status === 'no guidance source found' || !result.advice.sources || result.advice.sources.length === 0) ? (
                    <div style={{
                      border: '1px solid var(--border-card, #e2ece5)',
                      borderRadius: 'var(--radius-sm, 8px)',
                      backgroundColor: 'var(--bg-page, #f6faf7)',
                      padding: '0.75rem 1rem',
                      fontSize: '0.84rem',
                      color: 'var(--text-muted, #5e7b6e)',
                      fontStyle: 'italic',
                    }}>
                      {result.advice.status || 'no guidance source found'}
                    </div>
                  ) : (
                    <div style={{
                      border: '1px solid #bbf7d0',
                      borderRadius: 'var(--radius-sm, 8px)',
                      backgroundColor: '#f6fbf8',
                      padding: '1rem',
                    }}>
                      {/* Display name and kind */}
                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.5rem' }}>
                        <h4 style={{ margin: 0, fontSize: '1rem', fontWeight: 700, color: 'var(--text-dark, #122e22)' }}>
                          {result.advice.display_name}
                        </h4>
                        <span style={{
                          fontSize: '0.74rem',
                          fontWeight: 600,
                          textTransform: 'uppercase',
                          padding: '0.2rem 0.5rem',
                          borderRadius: '4px',
                          backgroundColor: result.advice.kind === 'healthy' ? '#dcfce7' : '#fee2e2',
                          color: result.advice.kind === 'healthy' ? '#15803d' : '#b91c1c',
                        }}>
                          {result.advice.kind}
                        </span>
                      </div>

                      {/* Summary */}
                      <div style={{ fontSize: '0.85rem', color: 'var(--text-dark, #122e22)', marginBottom: '0.75rem', lineHeight: 1.45 }}>
                        {result.advice.summary}
                      </div>

                      {/* "What you can do" list */}
                      {Array.isArray(result.advice.what_to_do) && result.advice.what_to_do.length > 0 && (
                        <div style={{ marginBottom: '0.75rem' }}>
                          <div style={{ fontSize: '0.84rem', fontWeight: 600, color: 'var(--text-dark, #122e22)', marginBottom: '0.3rem' }}>
                            {t('leaf.label_what_to_do')}
                          </div>
                          <ul style={{ margin: 0, paddingLeft: '1.25rem', fontSize: '0.82rem', color: 'var(--text-dark, #122e22)', lineHeight: 1.45 }}>
                            {result.advice.what_to_do.map((step, idx) => (
                              <li key={idx} style={{ marginBottom: '0.25rem' }}>
                                {step}
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {/* "When to get help" */}
                      {result.advice.when_to_get_help && (
                        <div style={{ fontSize: '0.82rem', color: 'var(--text-dark, #122e22)', marginBottom: '0.75rem', lineHeight: 1.4 }}>
                          <strong>{t('leaf.label_when_to_help')}</strong> {result.advice.when_to_get_help}
                        </div>
                      )}

                      {/* Source links */}
                      {Array.isArray(result.advice.sources) && result.advice.sources.length > 0 && (
                        <div style={{ fontSize: '0.78rem', color: 'var(--text-muted, #5e7b6e)', marginBottom: '0.75rem' }}>
                          <strong>{t('leaf.label_sources')}</strong>{' '}
                          {result.advice.sources.map((s, idx) => (
                            <span key={idx} style={{ marginRight: '0.6rem' }}>
                              <a
                                href={s.url}
                                target="_blank"
                                rel="noopener noreferrer"
                                style={{ color: 'var(--emerald, #00a86b)', textDecoration: 'underline' }}
                              >
                                {s.title}
                              </a>
                            </span>
                          ))}
                        </div>
                      )}

                      {/* Mandatory Visible Line */}
                      <div style={{
                        marginTop: '0.5rem',
                        padding: '0.5rem 0.75rem',
                        backgroundColor: '#fffbeb',
                        border: '1px solid #fef3c7',
                        borderRadius: '6px',
                        fontSize: '0.76rem',
                        color: '#92400e',
                        fontStyle: 'italic',
                        lineHeight: 1.35,
                      }}>
                        {t('leaf.draft_guidance_disclaimer')}
                      </div>
                    </div>
                  )
                )}

                {/* Model Metrics */}
                {result.model_info && (
                  <div style={{
                    display: 'flex',
                    flexWrap: 'wrap',
                    gap: '1rem',
                    fontSize: '0.78rem',
                    color: 'var(--text-muted, #5e7b6e)',
                    padding: '0.5rem 0.75rem',
                    backgroundColor: 'var(--bg-page, #f6faf7)',
                    borderRadius: '6px',
                  }}>
                    {result.model_info.test_macro_f1 !== undefined && result.model_info.test_macro_f1 !== null && (
                      <span>{t('leaf.metric_macro_f1')} <strong style={{ color: 'var(--text-dark, #122e22)' }}>{Number(result.model_info.test_macro_f1).toFixed(4)}</strong></span>
                    )}
                    {result.model_info.test_accuracy !== undefined && result.model_info.test_accuracy !== null && (
                      <span>{t('leaf.metric_accuracy')} <strong style={{ color: 'var(--text-dark, #122e22)' }}>{Number(result.model_info.test_accuracy).toFixed(4)}</strong></span>
                    )}
                    {result.model_info.date && (
                      <span>{t('leaf.metric_model_date')} <strong style={{ color: 'var(--text-dark, #122e22)' }}>{String(result.model_info.date).split('T')[0]}</strong></span>
                    )}
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Permanent Disclaimer Line */}
      <div className="leaf-check-footer-disclaimer">
        {isPaddy
          ? t('leaf.footer_paddy_disclaimer')
          : t('leaf.footer_not_diagnosis')}
      </div>
    </div>
  );
}
