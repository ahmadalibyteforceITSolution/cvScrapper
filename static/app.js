// HR TalentHub Vue 3 Application with Client-Side Image & Multi-Image PDF OCR + Side-by-Side Page Viewer
const { createApp, ref, computed, onMounted } = Vue;

// Configure PDF.js worker if loaded
if (window.pdfjsLib) {
  window.pdfjsLib.GlobalWorkerOptions.workerSrc =
    "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js";
}

const IMAGE_EXTS = new Set(["jpg", "jpeg", "png", "webp", "bmp", "tif", "tiff"]);
const DOC_EXTS = new Set(["docx", "doc", "txt"]);

// Persistent IndexedDB store for BOTH scanned page images AND candidate records
// Prevents any data loss on Vercel serverless cold starts / /tmp resets!
const LocalDB = (() => {
  const DB_NAME = "hr_talenthub_storage_v3";
  const PAGES_STORE = "pages";
  const CANDS_STORE = "candidates";
  let dbPromise = null;

  // Clean up old v2 cache so previously uploaded/sample CVs are removed
  try { indexedDB.deleteDatabase("hr_talenthub_storage_v2"); } catch (_) {}

  const openDb = () => {
    if (!dbPromise) {
      dbPromise = new Promise((resolve, reject) => {
        const req = indexedDB.open(DB_NAME, 1);
        req.onupgradeneeded = () => {
          const db = req.result;
          if (!db.objectStoreNames.contains(PAGES_STORE)) {
            db.createObjectStore(PAGES_STORE);
          }
          if (!db.objectStoreNames.contains(CANDS_STORE)) {
            db.createObjectStore(CANDS_STORE, { keyPath: "id" });
          }
        };
        req.onsuccess = () => resolve(req.result);
        req.onerror = () => reject(req.error);
      });
    }
    return dbPromise;
  };

  return {
    pages: {
      async save(key, pages) {
        try {
          const db = await openDb();
          return new Promise((resolve) => {
            const tx = db.transaction(PAGES_STORE, "readwrite");
            tx.objectStore(PAGES_STORE).put(pages, key);
            tx.oncomplete = () => resolve(true);
            tx.onerror = () => resolve(false);
          });
        } catch (_) {
          return false;
        }
      },
      async get(key) {
        try {
          const db = await openDb();
          return new Promise((resolve) => {
            const tx = db.transaction(PAGES_STORE, "readonly");
            const req = tx.objectStore(PAGES_STORE).get(key);
            req.onsuccess = () => resolve(req.result || null);
            req.onerror = () => resolve(null);
          });
        } catch (_) {
          return null;
        }
      },
      async remove(key) {
        try {
          const db = await openDb();
          return new Promise((resolve) => {
            const tx = db.transaction(PAGES_STORE, "readwrite");
            tx.objectStore(PAGES_STORE).delete(key);
            tx.oncomplete = () => resolve(true);
            tx.onerror = () => resolve(false);
          });
        } catch (_) {
          return false;
        }
      },
      async clear() {
        try {
          const db = await openDb();
          return new Promise((resolve) => {
            const tx = db.transaction(PAGES_STORE, "readwrite");
            tx.objectStore(PAGES_STORE).clear();
            tx.oncomplete = () => resolve(true);
            tx.onerror = () => resolve(false);
          });
        } catch (_) {
          return false;
        }
      }
    },
    candidates: {
      async putMany(list) {
        if (!list || !list.length) return;
        try {
          const db = await openDb();
          return new Promise((resolve) => {
            const tx = db.transaction(CANDS_STORE, "readwrite");
            const store = tx.objectStore(CANDS_STORE);
            for (const item of list) {
              if (item && item.id) {
                store.put(JSON.parse(JSON.stringify(item)));
              }
            }
            tx.oncomplete = () => resolve(true);
            tx.onerror = () => resolve(false);
          });
        } catch (_) {}
      },
      async getAll() {
        try {
          const db = await openDb();
          return new Promise((resolve) => {
            const tx = db.transaction(CANDS_STORE, "readonly");
            const req = tx.objectStore(CANDS_STORE).getAll();
            req.onsuccess = () => resolve(req.result || []);
            req.onerror = () => resolve([]);
          });
        } catch (_) {
          return [];
        }
      },
      async remove(id) {
        try {
          const db = await openDb();
          return new Promise((resolve) => {
            const tx = db.transaction(CANDS_STORE, "readwrite");
            tx.objectStore(CANDS_STORE).delete(id);
            tx.oncomplete = () => resolve(true);
            tx.onerror = () => resolve(false);
          });
        } catch (_) {
          return false;
        }
      },
      async clear() {
        try {
          const db = await openDb();
          return new Promise((resolve) => {
            const tx = db.transaction(CANDS_STORE, "readwrite");
            tx.objectStore(CANDS_STORE).clear();
            tx.oncomplete = () => resolve(true);
            tx.onerror = () => resolve(false);
          });
        } catch (_) {
          return false;
        }
      }
    }
  };
})();

const PageStore = LocalDB.pages;
const CandidateStore = LocalDB.candidates;

createApp({
  setup() {
    const candidates = ref([]);
    const searchQuery = ref("");
    const filterProfession = ref("ALL");
    const filterStatus = ref("ALL");
    const filterExp = ref("ALL");
    const sortBy = ref("match_desc");

    const isDragging = ref(false);
    const isUploading = ref(false);
    const uploadStatusMessage = ref("");
    const ocrSubMessage = ref("");
    const ocrProgress = ref(0);
    const pdfSplitMode = ref("auto");
    let cancelRequested = false;

    const selectedCandidate = ref(null);
    const editSkillsString = ref("");
    const showScannedPane = ref(false);
    const selectedPageImages = ref([]);
    const activePageIndex = ref(0);
    const pageZoom = ref(1.0);
    const staticPreviewManifest = ref({});
    let manifestLoadPromise = null;

    // Track explicitly deleted candidate IDs in localStorage so deleted profiles stay deleted across cold starts
    const DELETED_KEY = "hr_talenthub_deleted_ids_v1";
    const getDeletedIds = () => {
      try {
        return new Set(JSON.parse(localStorage.getItem(DELETED_KEY) || "[]"));
      } catch (_) {
        return new Set();
      }
    };
    const markDeletedId = (id) => {
      const s = getDeletedIds();
      s.add(id);
      try { localStorage.setItem(DELETED_KEY, JSON.stringify(Array.from(s))); } catch (_) {}
    };
    const clearDeletedIds = () => {
      try { localStorage.removeItem(DELETED_KEY); } catch (_) {}
    };

    // Load bundled static preview manifest once (for instant live original previews on Vercel CDN)
    const loadStaticPreviewManifest = () => {
      if (!manifestLoadPromise) {
        manifestLoadPromise = fetch("/previews/manifest.json")
          .then((res) => (res.ok ? res.json() : {}))
          .then((data) => {
            staticPreviewManifest.value = data || {};
            return staticPreviewManifest.value;
          })
          .catch(() => ({}));
      }
      return manifestLoadPromise;
    };

    const toastMessage = ref("");
    const toastType = ref("success");

    const activePageImage = computed(() => {
      return selectedPageImages.value[activePageIndex.value] || null;
    });

    // Extract readable page badge from filename (e.g. "Page 57", "Pages 74-75", "Image", "PDF")
    const getPageBadge = (filename) => {
      if (!filename) return "CV";
      const m = filename.match(/\[(Pages?\s+\d+(?:-\d+)?)\]/i);
      if (m) return m[1];
      const ext = (filename.split(".").pop() || "").toLowerCase();
      if (IMAGE_EXTS.has(ext)) return "Image";
      if (ext === "pdf") return "Page 1";
      if (ext === "docx" || ext === "doc") return "Word";
      return "CV";
    };

    // Parse page numbers from candidate filename like "file.pdf [Pages 74-75]" or "[Page 57]"
    const parsePageNumbersFromFilename = (filename, fallbackTotal = 1) => {
      if (!filename) return [1];
      const rangeMatch = filename.match(/\[Pages?\s+(\d+)-(\d+)\]/i);
      if (rangeMatch) {
        const start = parseInt(rangeMatch[1], 10);
        const end = parseInt(rangeMatch[2], 10);
        const nums = [];
        for (let p = start; p <= end; p++) nums.push(p);
        return nums;
      }
      const singleMatch = filename.match(/\[Page\s+(\d+)\]/i);
      if (singleMatch) {
        return [parseInt(singleMatch[1], 10)];
      }
      const all = [];
      for (let p = 1; p <= fallbackTotal; p++) all.push(p);
      return all;
    };

    // Reusable Tesseract worker
    let tesseractWorker = null;
    const getOcrWorker = async () => {
      if (!window.Tesseract) {
        throw new Error("Tesseract OCR library failed to load.");
      }
      if (!tesseractWorker) {
        ocrSubMessage.value = "Initializing OCR engine (first time only)...";
        tesseractWorker = await window.Tesseract.createWorker("eng", 1, {
          logger: (m) => {
            if (m.status === "recognizing text" && typeof m.progress === "number") {
              ocrSubMessage.value = `OCR recognition: ${Math.round(m.progress * 100)}%`;
            }
          }
        });
      }
      return tesseractWorker;
    };

    const cancelScan = () => {
      cancelRequested = true;
      uploadStatusMessage.value = "Stopping scan...";
    };

    // Capture a clean compressed JPEG preview from a canvas for side-by-side viewing
    const canvasToPreviewDataUrl = (sourceCanvas, maxWidth = 1100) => {
      let w = sourceCanvas.width;
      let h = sourceCanvas.height;
      if (w > maxWidth) {
        const ratio = maxWidth / w;
        w = Math.round(w * ratio);
        h = Math.round(h * ratio);
      }
      const previewCanvas = document.createElement("canvas");
      previewCanvas.width = w;
      previewCanvas.height = h;
      const ctx = previewCanvas.getContext("2d");
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(0, 0, w, h);
      ctx.drawImage(sourceCanvas, 0, 0, w, h);
      return previewCanvas.toDataURL("image/jpeg", 0.78);
    };

    // Preprocess image/canvas for sharper OCR (grayscale + mild contrast boost)
    const preprocessCanvasForOcr = (sourceCanvas) => {
      const ctx = sourceCanvas.getContext("2d", { willReadFrequently: true });
      const { width, height } = sourceCanvas;
      const imgData = ctx.getImageData(0, 0, width, height);
      const d = imgData.data;
      const contrast = 1.25;
      const intercept = 128 * (1 - contrast);

      for (let i = 0; i < d.length; i += 4) {
        const gray = 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
        const enhanced = Math.max(0, Math.min(255, gray * contrast + intercept));
        d[i] = d[i + 1] = d[i + 2] = enhanced;
      }
      ctx.putImageData(imgData, 0, 0);
      return sourceCanvas;
    };

    // Load a Blob/File image onto a properly scaled canvas (returns { ocrCanvas, previewDataUrl })
    const imageBlobToCanvases = (blob) => {
      return new Promise((resolve, reject) => {
        const url = URL.createObjectURL(blob);
        const img = new Image();
        img.onload = () => {
          URL.revokeObjectURL(url);
          let targetW = img.naturalWidth || img.width;
          let targetH = img.naturalHeight || img.height;
          if (targetW < 1400) {
            const scale = Math.min(2.2, 1600 / targetW);
            targetW = Math.round(targetW * scale);
            targetH = Math.round(targetH * scale);
          } else if (targetW > 2400) {
            const scale = 2400 / targetW;
            targetW = Math.round(targetW * scale);
            targetH = Math.round(targetH * scale);
          }
          const canvas = document.createElement("canvas");
          canvas.width = targetW;
          canvas.height = targetH;
          const ctx = canvas.getContext("2d");
          ctx.fillStyle = "#ffffff";
          ctx.fillRect(0, 0, targetW, targetH);
          ctx.drawImage(img, 0, 0, targetW, targetH);

          // Save full-color clean preview BEFORE grayscale OCR preprocessing
          const previewDataUrl = canvasToPreviewDataUrl(canvas, 1100);
          preprocessCanvasForOcr(canvas);
          resolve({ ocrCanvas: canvas, previewDataUrl });
        };
        img.onerror = (err) => {
          URL.revokeObjectURL(url);
          reject(err);
        };
        img.src = url;
      });
    };

    // OCR a standalone image File/Blob and return { text, previewDataUrl }
    const ocrImageBlob = async (blob) => {
      const worker = await getOcrWorker();
      const { ocrCanvas, previewDataUrl } = await imageBlobToCanvases(blob);
      const { data } = await worker.recognize(ocrCanvas);
      return {
        text: (data && data.text) ? data.text.trim() : "",
        previewDataUrl
      };
    };

    // Extract text, OCR every scanned/image page, AND capture page preview images for side-by-side viewer
    const scanPdfFile = async (file, fileIndex, totalFiles) => {
      if (!window.pdfjsLib) {
        throw new Error("PDF.js failed to load.");
      }
      const arrayBuffer = await file.arrayBuffer();
      const pdf = await window.pdfjsLib.getDocument({ data: arrayBuffer }).promise;
      const numPages = pdf.numPages;
      const pageTexts = [];
      const pagePreviews = {}; // { pageNum: dataUrl }

      for (let pageNum = 1; pageNum <= numPages; pageNum++) {
        if (cancelRequested) break;

        uploadStatusMessage.value = `Scanning ${file.name} (${fileIndex}/${totalFiles}) — Page ${pageNum} of ${numPages}`;
        ocrProgress.value = Math.round((pageNum / numPages) * 100);

        const page = await pdf.getPage(pageNum);
        const textContent = await page.getTextContent();
        const nativeText = (textContent.items || [])
          .map((item) => item.str || "")
          .join(" ")
          .replace(/\s{2,}/g, "\n")
          .trim();

        let hasImages = false;
        try {
          const ops = await page.getOperatorList();
          const OPS = window.pdfjsLib.OPS;
          for (let k = 0; k < ops.fnArray.length; k++) {
            const fn = ops.fnArray[k];
            if (
              fn === OPS.paintImageXObject ||
              fn === OPS.paintInlineImageXObject ||
              fn === OPS.paintImageMaskXObject
            ) {
              hasImages = true;
              break;
            }
          }
        } catch (_) {
          hasImages = nativeText.length < 80;
        }

        const needsOcr = nativeText.length < 120 && (hasImages || nativeText.length < 40);
        const renderScale = needsOcr ? 2.0 : 1.35;

        const viewport = page.getViewport({ scale: renderScale });
        const canvas = document.createElement("canvas");
        canvas.width = viewport.width;
        canvas.height = viewport.height;
        const ctx = canvas.getContext("2d");
        ctx.fillStyle = "#ffffff";
        ctx.fillRect(0, 0, canvas.width, canvas.height);

        await page.render({ canvasContext: ctx, viewport }).promise;

        // Capture clean preview image of this exact page
        pagePreviews[pageNum] = canvasToPreviewDataUrl(canvas, 1100);

        let finalPageText = nativeText;
        if (needsOcr) {
          ocrSubMessage.value = `Running OCR on Page ${pageNum}/${numPages}...`;
          preprocessCanvasForOcr(canvas);
          const worker = await getOcrWorker();
          const { data } = await worker.recognize(canvas);
          const ocrText = (data && data.text) ? data.text.trim() : "";
          if (ocrText) {
            finalPageText = nativeText ? `${nativeText}\n${ocrText}` : ocrText;
          }
        }

        pageTexts.push(finalPageText);
      }

      return { pageTexts, pagePreviews };
    };

    // Send extracted text items to backend /api/parse-text with automatic retry on transient Vercel errors
    const sendExtractedBatch = async (items, retries = 2) => {
      if (!items.length) return [];
      let lastErr = null;
      for (let attempt = 0; attempt <= retries; attempt++) {
        try {
          const res = await fetch("/api/parse-text", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ items })
          });
          const data = await res.json();
          if (res.ok && data.status === "success") {
            return data.candidates || [];
          }
          lastErr = new Error(data.detail || "Failed to parse extracted text");
        } catch (err) {
          lastErr = err;
        }
        if (attempt < retries) {
          await new Promise((r) => setTimeout(r, 800 * (attempt + 1)));
        }
      }
      throw lastErr || new Error("Failed to parse extracted text");
    };

    // Merge and persist candidates locally + server so Vercel /tmp resets NEVER hide or lose data
    const mergeAndSetCandidates = async (serverList = [], extraList = []) => {
      const deletedSet = getDeletedIds();
      const localList = await CandidateStore.getAll();
      const map = new Map();
      // Local IndexedDB first (persists across serverless cold starts)
      for (const c of localList) {
        if (c && c.id && !deletedSet.has(c.id)) map.set(c.id, c);
      }
      // Server records overwrite/add (skip explicitly deleted ones)
      for (const c of serverList) {
        if (c && c.id && !deletedSet.has(c.id)) map.set(c.id, c);
      }
      // Newly created records from current scan
      for (const c of extraList) {
        if (c && c.id) {
          deletedSet.delete(c.id);
          map.set(c.id, c);
        }
      }
      const merged = Array.from(map.values()).sort((a, b) => {
        const ta = a.created_at || "";
        const tb = b.created_at || "";
        return tb.localeCompare(ta);
      });
      candidates.value = merged;
      await CandidateStore.putMany(merged);
      return merged;
    };

    // Fetch from SQL Backend + merge with persistent local IndexedDB
    const fetchCandidates = async () => {
      try {
        let serverList = [];
        try {
          const res = await fetch("/api/candidates");
          const data = await res.json();
          if (data.status === "success") {
            serverList = data.candidates || [];
          }
        } catch (_) {}

        const merged = await mergeAndSetCandidates(serverList);

        // If Vercel /tmp was wiped (server has fewer records than local), re-sync in background
        if (merged.length > serverList.length) {
          fetch("/api/candidates/sync", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ candidates: merged })
          }).catch(() => {});
        }
      } catch (err) {
        console.error("Error fetching candidates:", err);
        showToast("Error loading records", "error");
      }
    };

    onMounted(() => {
      loadStaticPreviewManifest();
      fetchCandidates();
    });

    // KPI Computations
    const shortlistedCount = computed(() =>
      candidates.value.filter(c => c.status === "Shortlisted").length
    );

    const interviewingCount = computed(() =>
      candidates.value.filter(c => c.status === "Interviewing").length
    );

    const avgExperience = computed(() => {
      if (candidates.value.length === 0) return "0.0";
      const total = candidates.value.reduce((acc, c) => acc + (parseFloat(c.experience_years) || 0), 0);
      return (total / candidates.value.length).toFixed(1);
    });

    // Filtered and Sorted Candidates
    const filteredCandidates = computed(() => {
      const q = searchQuery.value.toLowerCase().trim();
      const prof = filterProfession.value;
      const status = filterStatus.value;
      const expF = filterExp.value;

      return candidates.value.filter(c => {
        const nameMatch = (c.name || "").toLowerCase().includes(q);
        const titleMatch = (c.title || "").toLowerCase().includes(q);
        const profMatch = (c.profession || "").toLowerCase().includes(q);
        const emailMatch = (c.email || "").toLowerCase().includes(q);
        const locMatch = (c.location || "").toLowerCase().includes(q);
        const skillsMatch = (c.skills || []).some(s => s.toLowerCase().includes(q));
        const passQuery = !q || nameMatch || titleMatch || profMatch || emailMatch || locMatch || skillsMatch;

        const passProf = (prof === "ALL") || (c.profession === prof);
        const passStatus = (status === "ALL") || (c.status === status);

        let passExp = true;
        const exp = parseFloat(c.experience_years) || 0;
        if (expF === "0-2") passExp = exp <= 2.0;
        else if (expF === "3-5") passExp = exp > 2.0 && exp <= 5.0;
        else if (expF === "5+") passExp = exp > 5.0;

        return passQuery && passProf && passStatus && passExp;
      }).sort((a, b) => {
        if (sortBy.value === "match_desc") {
          return (b.match_score || 0) - (a.match_score || 0);
        } else if (sortBy.value === "exp_desc") {
          return (b.experience_years || 0) - (a.experience_years || 0);
        } else if (sortBy.value === "name_asc") {
          return (a.name || "").localeCompare(b.name || "");
        }
        return 0;
      });
    });

    // Expand any .zip files into inner File objects
    const expandFilesIncludingZip = async (fileList) => {
      const expanded = [];
      for (let i = 0; i < fileList.length; i++) {
        const f = fileList[i];
        const ext = (f.name.split(".").pop() || "").toLowerCase();
        if (ext === "zip" && window.JSZip) {
          uploadStatusMessage.value = `Unpacking archive ${f.name}...`;
          const zip = await window.JSZip.loadAsync(f);
          const entries = Object.values(zip.files).filter(e => !e.dir);
          for (const entry of entries) {
            const innerName = entry.name.split("/").pop();
            const innerExt = (innerName.split(".").pop() || "").toLowerCase();
            if (innerExt === "pdf" || IMAGE_EXTS.has(innerExt) || DOC_EXTS.has(innerExt)) {
              const blob = await entry.async("blob");
              expanded.push(new File([blob], innerName, { type: blob.type }));
            }
          }
        } else if (ext === "pdf" || IMAGE_EXTS.has(ext) || DOC_EXTS.has(ext)) {
          expanded.push(f);
        }
      }
      return expanded;
    };

    // File Upload Handling
    const handleFileSelect = (e) => {
      if (e.target.files.length > 0) {
        uploadFiles(e.target.files);
        e.target.value = "";
      }
    };

    const handleDrop = (e) => {
      isDragging.value = false;
      if (e.dataTransfer.files.length > 0) {
        uploadFiles(e.dataTransfer.files);
      }
    };

    const uploadFiles = async (fileList) => {
      cancelRequested = false;
      isUploading.value = true;
      ocrProgress.value = 0;
      ocrSubMessage.value = "";

      let totalProcessed = 0;

      try {
        const allFiles = await expandFilesIncludingZip(fileList);
        if (allFiles.length === 0) {
          showToast("Please upload PDF, Image (JPG/PNG/WEBP), DOCX, TXT, or ZIP files", "error");
          return;
        }

        const docFiles = [];
        const scanFiles = [];
        for (const f of allFiles) {
          const ext = (f.name.split(".").pop() || "").toLowerCase();
          if (DOC_EXTS.has(ext)) {
            docFiles.push(f);
          } else {
            scanFiles.push(f);
          }
        }

        // 1. Upload DOCX/TXT directly to backend
        if (docFiles.length > 0 && !cancelRequested) {
          uploadStatusMessage.value = `Uploading & parsing ${docFiles.length} Word/Text CV(s)...`;
          const formData = new FormData();
          docFiles.forEach((f) => formData.append("files", f));
          formData.append("split_mode", pdfSplitMode.value);

          const res = await fetch("/api/upload", { method: "POST", body: formData });
          const result = await res.json();
          if (res.ok && result.status === "success") {
            const created = result.candidates || [];
            totalProcessed += result.processed_count || created.length;
            await mergeAndSetCandidates([], created);
          }
        }

        // 2. Scan Images & Multi-Image PDFs via client-side PDF.js + Tesseract.js OCR
        for (let i = 0; i < scanFiles.length; i++) {
          if (cancelRequested) break;
          const file = scanFiles[i];
          const ext = (file.name.split(".").pop() || "").toLowerCase();

          if (IMAGE_EXTS.has(ext)) {
            uploadStatusMessage.value = `OCR Scanning Image ${i + 1} of ${scanFiles.length}: ${file.name}`;
            ocrProgress.value = Math.round(((i + 1) / scanFiles.length) * 100);
            try {
              const { text, previewDataUrl } = await ocrImageBlob(file);
              if (text) {
                const createdList = await sendExtractedBatch([{ filename: file.name, text }]);
                totalProcessed += createdList.length;
                await mergeAndSetCandidates([], createdList);
                for (const cand of createdList) {
                  const pageArr = [{ pageNum: 1, dataUrl: previewDataUrl }];
                  await PageStore.save(cand.id, pageArr);
                  await PageStore.save(cand.filename, pageArr);
                  // Also persist live preview on server so "Original" opens from any tab/browser
                  fetch(`/api/candidates/${cand.id}/pages`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ pages: pageArr })
                  }).catch(() => {});
                }
              }
            } catch (err) {
              console.error(`OCR error on ${file.name}:`, err);
            }
          } else if (ext === "pdf") {
            try {
              const { pageTexts, pagePreviews } = await scanPdfFile(file, i + 1, scanFiles.length);
              if (pageTexts.length > 0) {
                uploadStatusMessage.value = `Extracting structured candidate data from ${file.name}...`;

                const storeCandidatePages = async (createdList) => {
                  for (const cand of createdList) {
                    const pNums = parsePageNumbersFromFilename(cand.filename, pageTexts.length);
                    const imgs = pNums
                      .filter((n) => pagePreviews[n])
                      .map((n) => ({ pageNum: n, dataUrl: pagePreviews[n] }));
                    if (imgs.length > 0) {
                      await PageStore.save(cand.id, imgs);
                      await PageStore.save(cand.filename, imgs);
                      // Also persist live page previews on server
                      fetch(`/api/candidates/${cand.id}/pages`, {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({ pages: imgs })
                      }).catch(() => {});
                    }
                  }
                };

                if (pdfSplitMode.value === "single") {
                  const createdList = await sendExtractedBatch([{
                    filename: file.name,
                    pages: pageTexts,
                    page_offset: 0,
                    split_mode: "single"
                  }]);
                  await mergeAndSetCandidates([], createdList);
                  await storeCandidatePages(createdList);
                  totalProcessed += createdList.length;
                } else {
                  const chunkSize = 25;
                  for (let start = 0; start < pageTexts.length; start += chunkSize) {
                    const chunk = pageTexts.slice(start, start + chunkSize);
                    const createdList = await sendExtractedBatch([{
                      filename: file.name,
                      pages: chunk,
                      page_offset: start,
                      split_mode: pdfSplitMode.value
                    }]);
                    await mergeAndSetCandidates([], createdList);
                    await storeCandidatePages(createdList);
                    totalProcessed += createdList.length;
                  }
                }
              }
            } catch (err) {
              console.error(`PDF scan error on ${file.name}:`, err);
            }
          }
        }

        await fetchCandidates();
        if (cancelRequested) {
          showToast(`Scan stopped. Saved ${totalProcessed} candidate(s) so far.`, "success");
        } else {
          showToast(`Successfully scanned and stored ${totalProcessed} candidate profile(s)!`, "success");
        }
      } catch (err) {
        console.error("Upload/Scan error:", err);
        showToast(err.message || "Error during scanning/upload", "error");
      } finally {
        isUploading.value = false;
        ocrProgress.value = 0;
        ocrSubMessage.value = "";
      }
    };

    // Inline Status Update
    const updateCandidateStatus = async (c) => {
      await CandidateStore.putMany([c]);
      try {
        await fetch(`/api/candidates/${c.id}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ status: c.status })
        });
        showToast(`Status updated to ${c.status}`, "success");
      } catch (err) {
        showToast(`Status saved locally (${c.status})`, "success");
      }
    };

    // Load cached page images for a candidate (IndexedDB -> Static Vercel CDN Manifest -> Live Server API)
    const loadCandidatePages = async (c) => {
      selectedPageImages.value = [];
      activePageIndex.value = 0;
      pageZoom.value = 1.0;
      let imgs = (await PageStore.get(c.id)) || (await PageStore.get(c.filename)) || [];
      if (!imgs || imgs.length === 0) {
        const manifest = await loadStaticPreviewManifest();
        if (manifest && manifest[c.id]) {
          imgs = manifest[c.id].map((p) => ({ pageNum: p.pageNum, dataUrl: p.url }));
        }
      }
      if (!imgs || imgs.length === 0) {
        try {
          const res = await fetch(`/api/candidates/${c.id}/pages`);
          if (res.ok) {
            const data = await res.json();
            if (data.pages && data.pages.length > 0) {
              imgs = data.pages.map((p) => ({ pageNum: p.pageNum, dataUrl: p.url }));
            }
          }
        } catch (_) {}
      }
      selectedPageImages.value = imgs;
      return imgs;
    };

    // Open original scanned page(s) directly in a new live browser tab with 1 click
    const openLiveOriginalPage = async (c) => {
      const imgs = await loadCandidatePages(c);
      if (imgs && imgs.length > 0) {
        if (imgs.length === 1 && (imgs[0].dataUrl.startsWith("/api/") || imgs[0].dataUrl.startsWith("/previews/"))) {
          window.open(imgs[0].dataUrl, "_blank");
          return;
        }
        const w = window.open("", "_blank");
        if (w) {
          const imgHtml = imgs
            .map((pg) => `<div style="margin:16px auto;text-align:center;"><div style="color:#cbd5e1;font:600 13px sans-serif;margin-bottom:8px;">${c.filename} — Page ${pg.pageNum}</div><img src="${pg.dataUrl}" style="max-width:100%;height:auto;border-radius:8px;box-shadow:0 10px 30px rgba(0,0,0,0.5);background:#fff;" /></div>`)
            .join("");
          w.document.write(
            `<html><head><title>Original Scanned Page — ${c.name || c.filename}</title></head>` +
            `<body style="margin:0;padding:16px;background:#0f172a;">${imgHtml}</body></html>`
          );
          w.document.close();
          return;
        }
      }
      // Fallback: open side-by-side drawer if no image cached yet
      await openPageView(c);
      showToast("Upload or scan the image/PDF in this browser to cache the live original page preview.", "error");
    };

    // Drawer management
    const openDrawer = async (c) => {
      selectedCandidate.value = JSON.parse(JSON.stringify(c));
      editSkillsString.value = (selectedCandidate.value.skills || []).join(", ");
      await loadCandidatePages(c);
      showScannedPane.value = selectedPageImages.value.length > 0;
    };

    // Direct 1-click button to open the exact scanned page side-by-side with scraped data
    const openPageView = async (c) => {
      selectedCandidate.value = JSON.parse(JSON.stringify(c));
      editSkillsString.value = (selectedCandidate.value.skills || []).join(", ");
      await loadCandidatePages(c);
      showScannedPane.value = true;
    };

    const toggleScannedPane = () => {
      showScannedPane.value = !showScannedPane.value;
    };

    const closeDrawer = () => {
      selectedCandidate.value = null;
      showScannedPane.value = false;
      selectedPageImages.value = [];
    };

    const openImageInNewTab = () => {
      if (!activePageImage.value) return;
      const w = window.open("", "_blank");
      if (w) {
        w.document.write(
          `<html><head><title>${selectedCandidate.value?.filename || "Scanned Page"}</title></head>` +
          `<body style="margin:0;background:#111;display:flex;justify-content:center;align-items:flex-start;">` +
          `<img src="${activePageImage.value.dataUrl}" style="max-width:100%;height:auto;" /></body></html>`
        );
        w.document.close();
      }
    };

    const saveCandidate = async () => {
      if (!selectedCandidate.value) return;

      const skillsList = editSkillsString.value
        .split(",")
        .map(s => s.trim())
        .filter(s => s.length > 0);

      const payload = {
        name: selectedCandidate.value.name,
        title: selectedCandidate.value.title,
        profession: selectedCandidate.value.profession,
        email: selectedCandidate.value.email,
        phone: selectedCandidate.value.phone,
        location: selectedCandidate.value.location,
        experience_years: parseFloat(selectedCandidate.value.experience_years) || 0,
        status: selectedCandidate.value.status,
        skills: skillsList,
        summary: selectedCandidate.value.summary
      };

      const updatedLocal = { ...selectedCandidate.value, ...payload };
      await CandidateStore.putMany([updatedLocal]);
      const idx = candidates.value.findIndex(x => x.id === updatedLocal.id);
      if (idx !== -1) candidates.value[idx] = updatedLocal;

      try {
        await fetch(`/api/candidates/${selectedCandidate.value.id}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });
        showToast("Candidate modifications saved!", "success");
        closeDrawer();
      } catch (err) {
        showToast("Saved locally!", "success");
        closeDrawer();
      }
    };

    const deleteCandidate = async (id) => {
      if (!confirm("Are you sure you want to permanently delete this candidate?")) return;
      markDeletedId(id);
      await CandidateStore.remove(id);
      await PageStore.remove(id);
      candidates.value = candidates.value.filter(c => c.id !== id);
      closeDrawer();
      try {
        await fetch(`/api/candidates/${id}`, { method: "DELETE" });
      } catch (_) {}
      await fetchCandidates();
      showToast("Candidate deleted", "success");
    };

    const clearAllCandidates = async () => {
      if (!confirm("Are you sure you want to delete ALL candidates?")) return;
      for (const c of candidates.value) {
        if (c && c.id) markDeletedId(c.id);
      }
      await CandidateStore.clear();
      await PageStore.clear();
      candidates.value = [];
      closeDrawer();
      try {
        await fetch("/api/candidates", { method: "DELETE" });
      } catch (_) {}
      showToast("All candidates cleared successfully", "success");
    };

    const restoreBundledDB = async () => {
      isUploading.value = true;
      uploadStatusMessage.value = "Restoring saved CV database...";
      try {
        clearDeletedIds();
        const res = await fetch("/api/restore-bundled", { method: "POST" });
        const data = await res.json();
        if (res.ok && data.status === "success") {
          await CandidateStore.clear();
          candidates.value = data.candidates || [];
          await CandidateStore.putMany(candidates.value);
          showToast(data.message || `Restored ${candidates.value.length} candidates!`, "success");
        } else {
          showToast("Failed to restore saved database", "error");
        }
      } catch (err) {
        showToast("Error restoring saved database", "error");
      } finally {
        isUploading.value = false;
      }
    };

    const loadSampleCVs = async () => {
      isUploading.value = true;
      uploadStatusMessage.value = "Scraping sample CVs and saving into SQL database...";
      try {
        const res = await fetch("/api/load-samples", { method: "POST" });
        const data = await res.json();
        if (data.status === "success") {
          await mergeAndSetCandidates([], data.candidates || []);
          showToast(data.message, "success");
        } else {
          showToast("Failed to load sample CVs", "error");
        }
      } catch (err) {
        showToast("Error connecting to server", "error");
      } finally {
        isUploading.value = false;
      }
    };

    // Helper to trigger browser file download from a POST blob response
    const downloadBlob = (blob, filename) => {
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 5000);
    };

    const exportMasterExcel = async () => {
      if (candidates.value.length === 0) {
        showToast("No candidates to export", "error");
        return;
      }
      let listToExport = candidates.value;
      if (filterStatus.value !== "ALL") {
        listToExport = listToExport.filter(c => (c.status || "").toLowerCase() === filterStatus.value.toLowerCase());
      }
      if (listToExport.length === 0) {
        showToast("No candidates match the selected status filter", "error");
        return;
      }
      showToast(`Generating 2-Sheet Excel for ${listToExport.length} candidate(s)...`, "success");
      try {
        const res = await fetch("/api/export/excel", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ candidates: listToExport })
        });
        if (!res.ok) throw new Error("Export failed");
        const blob = await res.blob();
        downloadBlob(blob, `HR_Candidates_Master_${Date.now()}.xlsx`);
      } catch (err) {
        showToast("Error generating Excel file", "error");
      }
    };

    const exportCandidateDoc = async (cand, type) => {
      const endpoint = type === "pdf" ? "/api/export/pdf" : "/api/export/word";
      const ext = type === "pdf" ? "pdf" : "docx";
      const safeName = (cand.name || "Candidate").replace(/[^a-zA-Z0-9_-]/g, "_");
      showToast(`Generating ${ext.toUpperCase()} for ${cand.name || "Candidate"}...`, "success");
      try {
        const res = await fetch(endpoint, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(cand)
        });
        if (!res.ok) throw new Error("Export failed");
        const blob = await res.blob();
        downloadBlob(blob, `CV_${safeName}_Standardized.${ext}`);
      } catch (err) {
        showToast(`Error exporting ${ext.toUpperCase()}`, "error");
      }
    };

    const getScoreColor = (score) => {
      if (!score || score < 60) return "text-rose-600 bg-rose-50";
      if (score < 80) return "text-amber-600 bg-amber-50";
      return "text-emerald-600 bg-emerald-50";
    };

    const getProfessionBadgeColor = (prof) => {
      const p = (prof || "").toLowerCase();
      if (p.includes("architect")) return "bg-emerald-100 text-emerald-800";
      if (p.includes("interior")) return "bg-violet-100 text-violet-800";
      if (p.includes("supervisor") || p.includes("site")) return "bg-amber-100 text-amber-800";
      if (p.includes("seo")) return "bg-amber-100 text-amber-800";
      if (p.includes("graphic")) return "bg-pink-100 text-pink-800";
      if (p.includes("ui") || p.includes("ux")) return "bg-purple-100 text-purple-800";
      if (p.includes("backend")) return "bg-blue-100 text-blue-800";
      if (p.includes("frontend")) return "bg-cyan-100 text-cyan-800";
      if (p.includes("full stack") || p.includes("fullstack")) return "bg-indigo-100 text-indigo-800";
      if (p.includes("mobile")) return "bg-teal-100 text-teal-800";
      if (p.includes("data") || p.includes("ai")) return "bg-rose-100 text-rose-800";
      if (p.includes("hr")) return "bg-sky-100 text-sky-800";
      if (p.includes("cloud") || p.includes("devops")) return "bg-orange-100 text-orange-800";
      if (p.includes("marketing")) return "bg-yellow-100 text-yellow-800";
      return "bg-slate-100 text-slate-800";
    };

    const getStatusBadgeStyle = (status) => {
      const map = {
        "Shortlisted": "bg-emerald-50 text-emerald-700 border-emerald-200",
        "Interviewing": "bg-amber-50 text-amber-700 border-amber-200",
        "New": "bg-blue-50 text-blue-700 border-blue-200",
        "On Hold": "bg-slate-100 text-slate-700 border-slate-200",
        "Rejected": "bg-rose-50 text-rose-700 border-rose-200"
      };
      return map[status] || map["New"];
    };

    const showToast = (msg, type = "success") => {
      toastMessage.value = msg;
      toastType.value = type;
      setTimeout(() => {
        toastMessage.value = "";
      }, 4000);
    };

    return {
      candidates,
      searchQuery,
      filterProfession,
      filterStatus,
      filterExp,
      sortBy,
      isDragging,
      isUploading,
      uploadStatusMessage,
      ocrSubMessage,
      ocrProgress,
      pdfSplitMode,
      selectedCandidate,
      editSkillsString,
      showScannedPane,
      selectedPageImages,
      activePageIndex,
      activePageImage,
      pageZoom,
      toastMessage,
      toastType,
      shortlistedCount,
      interviewingCount,
      avgExperience,
      filteredCandidates,
      getPageBadge,
      handleFileSelect,
      handleDrop,
      cancelScan,
      updateCandidateStatus,
      openDrawer,
      openPageView,
      openLiveOriginalPage,
      toggleScannedPane,
      closeDrawer,
      openImageInNewTab,
      saveCandidate,
      deleteCandidate,
      clearAllCandidates,
      restoreBundledDB,
      loadSampleCVs,
      exportMasterExcel,
      exportCandidateDoc,
      getScoreColor,
      getStatusBadgeStyle,
      getProfessionBadgeColor
    };
  }
}).mount("#app");
