import React, { useState, useRef, useMemo, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate, Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Camera, Upload, ArrowLeft, CheckCircle2, AlertTriangle,
  RefreshCw, Check, ArrowRight, ShieldCheck, Sparkles, X, AlertCircle
} from 'lucide-react';

import { apiFetch, ApiError } from '../utils/api.js';
import { formatCurrency } from '../utils/formatters.js';
import SectionCard from '../components/SectionCard.jsx';
import { useToast } from '../components/Toast.jsx';
import { buildReceiptExpense } from '../lib/receiptDraft.js';

const VALID_CATEGORIES = [
  'seed', 'fertilizer', 'agrochemical', 'labour',
  'machinery', 'fuel', 'irrigation', 'other'
];

export default function BillScanPage() {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { showToast } = useToast() || {};

  const fileInputRef = useRef(null);
  const [selectedFile, setSelectedFile] = useState(null);
  const [imagePreviewUrl, setImagePreviewUrl] = useState(null);
  const [isScanning, setIsScanning] = useState(false);
  const [scanError, setScanError] = useState('');

  // Scanned item review state
  const [scannedItem, setScannedItem] = useState(null);
  const [isAccepted, setIsAccepted] = useState(false);
  const [activityCode, setActivityCode] = useState('');
  const requestId = useRef(null);
  const scanVersion = useRef(0);
  useEffect(() => () => { if (imagePreviewUrl) URL.revokeObjectURL(imagePreviewUrl); }, [imagePreviewUrl]);
  const { data: activitiesData, isError: activitiesError } = useQuery({ queryKey: ['activityCodes'], queryFn: () => apiFetch('/activity-codes') });
  const activities = activitiesData?.items || activitiesData || [];

  // Check feature flag
  const searchParams = typeof window !== 'undefined' ? new URLSearchParams(window.location.search) : null;
  const billUrlParam = searchParams?.get('bill');
  const billWindowFlag = typeof window !== 'undefined' ? window.__BILL_SCAN__ : undefined;
  const isBillScanEnabled = (() => {
    if (billUrlParam === 'off') return false;
    if (billWindowFlag === 'off' || billWindowFlag === false) return false;
    if (billUrlParam === 'on') return true;
    if (billWindowFlag === 'on' || billWindowFlag === true) return true;
    return (import.meta.env?.VITE_BILL_SCAN === 'on' || import.meta.env?.VITE_BILL_SCAN === 'true');
  })();

  // 1. Fetch active cultivation cycle
  const { data: cyclesData, isLoading: isCyclesLoading } = useQuery({
    queryKey: ['cycles-active'],
    queryFn: () => apiFetch('/cycles?status=active&pageSize=1'),
  });

  const activeCycle = useMemo(() => {
    if (!cyclesData) return null;
    const items = cyclesData.items || cyclesData;
    if (Array.isArray(items)) {
    return items.find(c => c.status === 'active') || null;
    }
    return null;
  }, [cyclesData]);

  // Downscale helper before upload
  const downscaleImageIfNeeded = (file) => {
    return new Promise((resolve) => {
      if (!window.Image || !window.HTMLCanvasElement || typeof window.URL?.createObjectURL !== 'function') {
        return resolve(file);
      }
      try {
        const img = new Image();
        const objectUrl = URL.createObjectURL(file);
        let resolved = false;
        const cleanup = () => {
          try { URL.revokeObjectURL(objectUrl); } catch {}
        };
        const timer = setTimeout(() => {
          if (!resolved) {
            resolved = true;
            cleanup();
            resolve(file);
          }
        }, 300);

        img.onload = () => {
          if (resolved) return;
          resolved = true;
          clearTimeout(timer);
          try {
            const maxDimension = 1600;
            let { width, height } = img;
            if (width <= maxDimension && height <= maxDimension) {
              cleanup();
              return resolve(file);
            }
            if (width > height) {
              height = Math.round((height * maxDimension) / width);
              width = maxDimension;
            } else {
              width = Math.round((width * maxDimension) / height);
              height = maxDimension;
            }
            const canvas = document.createElement('canvas');
            canvas.width = width;
            canvas.height = height;
            const ctx = canvas.getContext('2d');
            ctx.drawImage(img, 0, 0, width, height);
            canvas.toBlob((blob) => {
              cleanup();
              if (blob) {
                const resized = new File([blob], file.name.replace(/\.[^/.]+$/, '') + '.jpg', { type: 'image/jpeg' });
                resolve(resized);
              } else {
                resolve(file);
              }
            }, 'image/jpeg', 0.85);
          } catch {
            cleanup();
            resolve(file);
          }
        };
        img.onerror = () => {
          if (resolved) return;
          resolved = true;
          clearTimeout(timer);
          cleanup();
          resolve(file);
        };
        img.src = objectUrl;
      } catch {
        resolve(file);
      }
    });
  };

  // Handle file selection
  const handleFileChange = (e) => {
    scanVersion.current += 1;
    setSelectedFile(null);
    setImagePreviewUrl(null);
    setScannedItem(null);
    setIsAccepted(false);
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size === 0) {
      setScanError(t('billScan.emptyFile'));
      return;
    }
    if (!['image/png', 'image/jpeg'].includes(file.type)) {
      setScanError(t('billScan.invalidType'));
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setScanError(t('billScan.fileTooLarge'));
      return;
    }

    setScanError('');
    setSelectedFile(file);
    setIsAccepted(false);
    setScannedItem(null);

    // Create preview
    if (imagePreviewUrl) {
      URL.revokeObjectURL(imagePreviewUrl);
    }
    setImagePreviewUrl(URL.createObjectURL(file));
  };

  // Scan bill API call
  const handleScanBill = async () => {
    if (!selectedFile) return;
    setIsScanning(true);
    setScanError('');
    setScannedItem(null);
    setIsAccepted(false);
    const version = scanVersion.current;

    try {
      const uploadFile = await downscaleImageIfNeeded(selectedFile);
      const res = await apiFetch('/bill-scan', {
        method: 'POST',
        headers: { 'Content-Type': uploadFile.type },
        body: uploadFile,
      });

      const items = res?.items || [];
      if (version !== scanVersion.current) return;
      if (items.length > 0) {
        const row = items[0];
        setScannedItem({
          description: row.description || 'Scanned bill',
          category: VALID_CATEGORIES.includes(row.category) ? row.category : 'other',
          totalAmount: row.totalAmount !== null && row.totalAmount !== undefined ? String(row.totalAmount) : '',
          entryDate: res.date === null ? '' : (row.dateISO || row.date || ''),
          reasons: Array.isArray(row.reasons) ? row.reasons : [],
          status: row.status || 'ok'
        });
        setIsAccepted(false);
        requestId.current = crypto.randomUUID();
        if (showToast) {
          showToast(t('billScan.photoProcessed'), 'info');
        }
      } else {
        setScanError(t('billScan.errorGeneric'));
      }
    } catch (err) {
      if (version !== scanVersion.current) return;
      if (err.status === 503) {
        setScanError(t('billScan.errorDownstream'));
      } else if (err.status === 413) {
        setScanError(t('billScan.fileTooLarge'));
      } else {
        setScanError(err.message || t('billScan.errorGeneric'));
      }
    } finally {
      setIsScanning(false);
    }
  };

  // 2. Save Mutation
  const saveMutation = useMutation({
    mutationFn: async () => {
      if (!activeCycle?._id) {
        throw new Error(t('billScan.noActiveCycle'));
      }
      if (!scannedItem?.totalAmount) {
        throw new Error('Please enter a valid expense amount.');
      }

      const payload = buildReceiptExpense({ item: scannedItem, cycleId: activeCycle._id, activityCode, clientRequestId: requestId.current });

      return apiFetch('/expenses', {
        method: 'POST',
        body: JSON.stringify(payload)
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['expenses'] });
      queryClient.invalidateQueries({ queryKey: ['cycleSummary'] });
      queryClient.invalidateQueries({ queryKey: ['variance'] });
      queryClient.invalidateQueries({ queryKey: ['cycles'] });
      queryClient.invalidateQueries({ queryKey: ['cycle-summary'] });
      if (showToast) {
        showToast('Expense recorded successfully from scanned bill!', 'success');
      }
      navigate('/tracker/records');
    },
    onError: (err) => {
      setScanError(err.message || 'Failed to save expense.');
    }
  });

  return (
    <div id="bill-scan-page" className="max-w-4xl mx-auto space-y-6 pb-12">
      {/* Top Header */}
      <div className="flex items-center justify-between border-b border-border pb-4">
        <div className="flex items-center gap-3">
          <Link
            to="/tracker/records"
            aria-label={t('app.back')}
            className="p-2 rounded-control text-slate-500 hover:text-slate-800 hover:bg-white border border-border transition-colors"
          >
            <ArrowLeft size={20} />
          </Link>
          <div>
            <h1 className="text-xl font-bold text-slate-900 flex items-center gap-2">
              <Camera size={22} className="text-teal-700" />
              <span>{t('nav.billScanner', 'Bill Scanner')}</span>
            </h1>
            <p className="text-xs text-slate-500">
              {t('billScan.scanSubtitle', 'Scan a bill or receipt to automatically extract and record expense')}
            </p>
          </div>
        </div>

        <Link
          to="/tracker/add"
          className="text-xs font-semibold text-primary hover:underline flex items-center gap-1"
        >
          <span>{t('form.addTitle')}</span>
          <ArrowRight size={14} />
        </Link>
      </div>

      {/* Feature Flag Warning if Disabled */}
      {!isBillScanEnabled && (
        <div className="p-4 bg-amber-50 border border-amber-300 rounded-card flex items-start gap-3 text-amber-900 text-xs">
          <AlertCircle size={18} className="text-amber-700 shrink-0 mt-0.5" />
          <div>
            <p className="font-bold">Bill Scanner is currently gated by feature flag.</p>
            <p className="mt-1">To enable it in your browser, add <code className="bg-amber-100 px-1 py-0.5 rounded font-mono">?bill=on</code> to the address bar URL or set <code className="bg-amber-100 px-1 py-0.5 rounded font-mono">VITE_BILL_SCAN=on</code> in <code className="font-mono">client/.env</code>.</p>
          </div>
        </div>
      )}

      {/* No Active Cycle Banner */}
      {!isCyclesLoading && !activeCycle && (
        <div className="p-4 bg-amber-50 border border-amber-300 rounded-card flex items-center justify-between gap-4 text-xs">
          <div className="flex items-center gap-2 text-amber-900">
            <AlertTriangle size={18} className="text-amber-600 shrink-0" />
            <span>{t('billScan.noActiveCycle', 'Please activate a cultivation cycle before recording expenses.')}</span>
          </div>
          <button
            onClick={() => navigate('/setup')}
            className="px-3 py-1.5 bg-amber-600 text-white rounded-control font-bold hover:bg-amber-700 transition-colors shrink-0"
          >
            {t('nav.settings', 'Setup Cycle')}
          </button>
        </div>
      )}

      {/* Main Upload / Camera Card */}
      <SectionCard number="1" title={t('billScan.scanButton', 'Scan Bill')}>
        <div className="space-y-4">
          <input
            type="file"
            ref={fileInputRef}
            id="bill-scan-page-file-input"
            data-testid="bill-file-input"
            accept="image/png,image/jpeg"
            capture="environment"
            onChange={handleFileChange}
            className="hidden"
          />

          {/* Drag & Drop / Click Zone */}
          <div
            onClick={() => fileInputRef.current?.click()}
            role="button"
            tabIndex={0}
            aria-label={t('billScan.selectImage', 'Select receipt image')}
            onKeyDown={event => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); fileInputRef.current?.click(); } }}
            className="border-2 border-dashed border-teal-300 hover:border-teal-500 bg-teal-50/40 hover:bg-teal-50/70 transition-all rounded-card p-6 sm:p-10 flex flex-col items-center justify-center cursor-pointer text-center group"
          >
            <div className="p-3 bg-teal-100 text-teal-800 rounded-full group-hover:scale-105 transition-transform mb-3 shadow-sm">
              <Camera size={32} />
            </div>
            <p className="text-sm font-bold text-slate-800">
              {selectedFile ? selectedFile.name : 'Tap to Take Photo or Select Receipt Image'}
            </p>
            <p className="text-xs text-slate-500 mt-1">
              Supports PNG, JPEG up to 5 MB. Photos are processed in memory and never stored on disk.
            </p>

            {selectedFile && (
              <span className="mt-2 text-[11px] font-mono px-2 py-0.5 bg-teal-200 text-teal-900 rounded">
                {(selectedFile.size / 1024).toFixed(1)} KB selected
              </span>
            )}
          </div>

          {/* Action buttons */}
          <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="flex items-center gap-2 px-4 py-2 text-xs font-semibold bg-white border border-border text-slate-700 hover:bg-slate-50 rounded-control transition-colors"
            >
              <Upload size={15} />
              <span>{selectedFile ? 'Change Image' : 'Select File'}</span>
            </button>

            <button
              type="button"
              id="bill-scan-page-submit-btn"
              onClick={handleScanBill}
              disabled={!selectedFile || isScanning}
              className="flex items-center gap-2 px-6 py-2.5 text-xs font-bold bg-teal-700 hover:bg-teal-800 disabled:opacity-50 text-white rounded-control transition-colors shadow-sm"
            >
              <Sparkles size={16} />
              <span>{isScanning ? t('billScan.scanning', 'Scanning bill...') : t('billScan.scanButton', 'Scan Bill')}</span>
            </button>
          </div>

          {/* Error Message */}
          {scanError && (
            <div className="p-3 bg-red-50 border border-red-200 rounded-control flex items-center justify-between text-red-800 text-xs">
              <span>{scanError}</span>
              <button type="button" onClick={() => setScanError('')} className="text-red-500 hover:text-red-700">
                <X size={15} />
              </button>
            </div>
          )}
        </div>
      </SectionCard>

      {imagePreviewUrl && <img src={imagePreviewUrl} alt={t('billScan.preview', 'Selected receipt preview')} className="max-h-80 w-auto mx-auto rounded-card border border-border" />}

      {/* Scanned Result Review Card */}
      {scannedItem && (
        <SectionCard number="2" title={t('billScan.reviewTitle')}>
          <div className="space-y-4">
            <label className="block text-sm font-semibold">
              {t('billScan.activityCode', 'Activity code (required)')}
              <select aria-label={t('billScan.activityCode', 'Activity code (required)')} value={activityCode} onChange={event => { setActivityCode(event.target.value); setIsAccepted(false); }} className="block w-full p-2 border rounded-control mt-1">
                <option value="">{t('billScan.chooseActivity', 'Choose an activity')}</option>
                {Array.isArray(activities) && activities.map(activity => <option key={activity._id} value={activity._id}>{activity.code} · {activity.nameSi || activity.nameEn || activity.labelSi || activity.labelEn || activity.description || activity.code}</option>)}
              </select>
            </label>
            {(activitiesError || !activities.length) && <p role="alert">{t('billScan.noActivities', 'Activity codes are unavailable. Import the confirmed activity list before saving. No codes are invented by the scanner.')}</p>}
            <div className="p-4 bg-slate-50 border border-border rounded-control space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4">
                {/* Vendor / Description */}
                <div>
                  <label className="block text-[11px] font-bold text-slate-600 uppercase mb-1">
                    {t('billScan.vendorItem')}
                  </label>
                  <input
                    type="text"
                    value={scannedItem.description}
                    onChange={(e) => {
                      setScannedItem(prev => ({ ...prev, description: e.target.value }));
                      setIsAccepted(false);
                    }}
                    className="w-full text-xs p-2 bg-white border border-border rounded-control focus:ring-1 focus:ring-teal-700"
                  />
                </div>

                {/* Entry Date */}
                <div>
                  <label className="block text-[11px] font-bold text-slate-600 uppercase mb-1">
                    {t('billScan.receiptDate')}
                  </label>
                  <input
                    type="date"
                    value={scannedItem.entryDate}
                    onChange={(e) => {
                      setScannedItem(prev => ({ ...prev, entryDate: e.target.value }));
                      setIsAccepted(false);
                    }}
                    className="w-full text-xs p-2 bg-white border border-border rounded-control focus:ring-1 focus:ring-teal-700"
                  />
                </div>

                {/* Category */}
                <div>
                  <label className="block text-[11px] font-bold text-slate-600 uppercase mb-1">
                    {t('billScan.categoryLabel')}
                  </label>
                  <select
                    value={scannedItem.category}
                    onChange={(e) => {
                      setScannedItem(prev => ({ ...prev, category: e.target.value }));
                      setIsAccepted(false);
                    }}
                    className="w-full text-xs p-2 bg-white border border-border rounded-control focus:ring-1 focus:ring-teal-700 font-semibold"
                  >
                    {VALID_CATEGORIES.map(cat => (
                      <option key={cat} value={cat}>
                        {t(`categories.${cat}`, cat)}
                      </option>
                    ))}
                  </select>
                </div>

                {/* Total Amount */}
                <div>
                  <label className="block text-[11px] font-bold text-slate-600 uppercase mb-1">
                    {t('billScan.amountLabel')}
                  </label>
                  <input
                    type="number"
                    value={scannedItem.totalAmount}
                    onChange={(e) => {
                      setScannedItem(prev => ({ ...prev, totalAmount: e.target.value }));
                      setIsAccepted(false);
                    }}
                    className="w-full text-xs p-2 bg-white border border-border rounded-control focus:ring-1 focus:ring-teal-700 font-bold font-mono"
                  />
                </div>
              </div>

              {/* Reason badges if any */}
              {scannedItem.reasons && scannedItem.reasons.length > 0 && (
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {scannedItem.reasons.map((r, i) => (
                    <span
                      key={i}
                      className="px-2 py-0.5 rounded text-[10px] font-semibold bg-amber-100 text-amber-900 border border-amber-200"
                    >
                      {t(`voice.reasons.${r}`, r)}
                    </span>
                  ))}
                </div>
              )}
            </div>

            {/* Accept & Save Action Bar */}
            <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
              <button
                type="button"
                id="btn-accept-scanned-bill"
                onClick={() => setIsAccepted(true)}
                className={`flex items-center gap-1.5 px-4 py-2 text-xs font-semibold rounded-control transition-colors ${
                  isAccepted
                    ? 'bg-emerald-100 text-emerald-800 border border-emerald-300'
                    : 'bg-emerald-600 hover:bg-emerald-700 text-white shadow-sm'
                }`}
              >
                <Check size={14} />
                <span>{isAccepted ? t('billScan.accepted') : t('voice.acceptAmount', 'Accept Scanned Values')}</span>
              </button>

              <div className="flex items-center gap-3">
                <button
                  type="button"
                  onClick={() => {
                    navigate('/tracker/add', {
                      state: {
                        initialExpense: {
                          entryDate: scannedItem.entryDate,
                          category: scannedItem.category,
                          amount: scannedItem.totalAmount,
                          description: scannedItem.description
                        }
                      }
                    });
                  }}
                  className="px-4 py-2 text-xs font-semibold bg-white border border-border text-slate-700 hover:bg-slate-50 rounded-control transition-colors"
                >
                  {t('billScan.fullForm')}
                </button>

                <button
                  type="button"
                  id="btn-save-scanned-expense"
                  onClick={() => saveMutation.mutate()}
                  disabled={!isAccepted || saveMutation.isPending || !activityCode || !activeCycle}
                  className="flex items-center gap-2 px-6 py-2.5 text-xs font-bold bg-primary hover:bg-emerald-900 disabled:opacity-40 text-white rounded-control transition-colors shadow-sm"
                >
                  <CheckCircle2 size={16} />
                  <span>{saveMutation.isPending ? t('billScan.saving') : t('billScan.saveExpense')}</span>
                </button>
              </div>
            </div>
          </div>
        </SectionCard>
      )}
    </div>
  );
}
