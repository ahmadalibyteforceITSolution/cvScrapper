// HR TalentHub Vue 3 Application with Client-Side Image & Multi-Image PDF OCR
const { createApp, ref, computed, onMounted } = Vue;

// Configure PDF.js worker if loaded
if (window.pdfjsLib) {
  window.pdfjsLib.GlobalWorkerOptions.workerSrc =
    "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js";
}

const IMAGE_EXTS = new Set(["jpg", "jpeg", "png", "webp", "bmp", "tif", "tiff"]);
const DOC_EXTS = new Set(["docx", "doc", "txt"]);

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

    const toastMessage = ref("");
    const toastType = ref("success");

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

    // Load a Blob/File image onto a properly scaled canvas for OCR
    const imageBlobToCanvas = (blob) => {
      return new Promise((resolve, reject) => {
        const url = URL.createObjectURL(blob);
        const img = new Image();
        img.onload = () => {
          URL.revokeObjectURL(url);
          let targetW = img.naturalWidth || img.width;
          let targetH = img.naturalHeight || img.height;
          // Upscale small images, cap huge images for speed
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
          resolve(preprocessCanvasForOcr(canvas));
        };
        img.onerror = (err) => {
          URL.revokeObjectURL(url);
          reject(err);
        };
        img.src = url;
      });
    };

    // OCR a standalone image File/Blob
    const ocrImageBlob = async (blob) => {
      const worker = await getOcrWorker();
      const canvas = await imageBlobToCanvas(blob);
      const { data } = await worker.recognize(canvas);
      return (data && data.text) ? data.text.trim() : "";
    };

    // Extract text & OCR every scanned/image page of a PDF in browser (supports huge multi-image PDFs!)
    const scanPdfFile = async (file, fileIndex, totalFiles) => {
      if (!window.pdfjsLib) {
        throw new Error("PDF.js failed to load.");
      }
      const arrayBuffer = await file.arrayBuffer();
      const pdf = await window.pdfjsLib.getDocument({ data: arrayBuffer }).promise;
      const numPages = pdf.numPages;
      const pageTexts = [];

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

        // Check if page has embedded images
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

        let finalPageText = nativeText;

        // If page is image-only, low-text, or contains embedded images with little text, run OCR on rendered page
        if (nativeText.length < 120 && (hasImages || nativeText.length < 40)) {
          ocrSubMessage.value = `Running OCR on Page ${pageNum}/${numPages}...`;
          const viewport = page.getViewport({ scale: 2.0 });
          const canvas = document.createElement("canvas");
          canvas.width = viewport.width;
          canvas.height = viewport.height;
          const ctx = canvas.getContext("2d");
          ctx.fillStyle = "#ffffff";
          ctx.fillRect(0, 0, canvas.width, canvas.height);

          await page.render({ canvasContext: ctx, viewport }).promise;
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

      return pageTexts;
    };

    // Send extracted text items to backend /api/parse-text
    const sendExtractedBatch = async (items) => {
      if (!items.length) return 0;
      const res = await fetch("/api/parse-text", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ items })
      });
      const data = await res.json();
      if (res.ok && data.status === "success") {
        return data.processed_count || 0;
      }
      throw new Error(data.detail || "Failed to parse extracted text");
    };

    // Fetch from SQL Backend
    const fetchCandidates = async () => {
      try {
        const res = await fetch("/api/candidates");
        const data = await res.json();
        if (data.status === "success") {
          candidates.value = data.candidates || [];
        }
      } catch (err) {
        console.error("Error fetching candidates:", err);
        showToast("Error loading SQL records", "error");
      }
    };

    onMounted(() => {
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
            totalProcessed += result.processed_count || 0;
            await fetchCandidates();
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
              const text = await ocrImageBlob(file);
              if (text) {
                const count = await sendExtractedBatch([{ filename: file.name, text }]);
                totalProcessed += count;
                if ((i + 1) % 3 === 0 || i === scanFiles.length - 1) {
                  await fetchCandidates();
                }
              }
            } catch (err) {
              console.error(`OCR error on ${file.name}:`, err);
            }
          } else if (ext === "pdf") {
            try {
              const pages = await scanPdfFile(file, i + 1, scanFiles.length);
              if (pages.length > 0) {
                uploadStatusMessage.value = `Extracting structured candidate data from ${file.name}...`;
                // Send in chunks of 25 pages for huge PDFs to stay well under Vercel payload limits
                if (pdfSplitMode.value === "single") {
                  const count = await sendExtractedBatch([{
                    filename: file.name,
                    pages,
                    split_mode: "single"
                  }]);
                  totalProcessed += count;
                } else {
                  const chunkSize = 25;
                  for (let start = 0; start < pages.length; start += chunkSize) {
                    const chunk = pages.slice(start, start + chunkSize);
                    const chunkLabel = pages.length > chunkSize
                      ? `${file.name} [Batch ${Math.floor(start / chunkSize) + 1}]`
                      : file.name;
                    const count = await sendExtractedBatch([{
                      filename: chunkLabel,
                      pages: chunk,
                      split_mode: pdfSplitMode.value
                    }]);
                    totalProcessed += count;
                    await fetchCandidates();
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
      try {
        const res = await fetch(`/api/candidates/${c.id}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ status: c.status })
        });
        if (res.ok) {
          showToast(`Status updated to ${c.status}`, "success");
        }
      } catch (err) {
        showToast("Failed to update status", "error");
      }
    };

    // Drawer management
    const openDrawer = (c) => {
      selectedCandidate.value = JSON.parse(JSON.stringify(c));
      editSkillsString.value = (selectedCandidate.value.skills || []).join(", ");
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

      try {
        const res = await fetch(`/api/candidates/${selectedCandidate.value.id}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });

        if (res.ok) {
          showToast("Candidate modifications saved to SQL database!", "success");
          await fetchCandidates();
          selectedCandidate.value = null;
        } else {
          showToast("Failed to save changes", "error");
        }
      } catch (err) {
        showToast("Error updating record", "error");
      }
    };

    const deleteCandidate = async (id) => {
      if (!confirm("Are you sure you want to permanently delete this candidate from SQL database?")) return;
      try {
        const res = await fetch(`/api/candidates/${id}`, { method: "DELETE" });
        if (res.ok) {
          showToast("Candidate deleted", "success");
          await fetchCandidates();
          selectedCandidate.value = null;
        }
      } catch (err) {
        showToast("Error deleting candidate", "error");
      }
    };

    const clearAllCandidates = async () => {
      if (!confirm("Are you sure you want to delete ALL candidates from the SQL database?")) return;
      try {
        const res = await fetch("/api/candidates", { method: "DELETE" });
        if (res.ok) {
          candidates.value = [];
          showToast("SQL database cleared successfully", "success");
        }
      } catch (err) {
        showToast("Error clearing database", "error");
      }
    };

    const loadSampleCVs = async () => {
      isUploading.value = true;
      uploadStatusMessage.value = "Scraping sample CVs and saving into SQL database...";
      try {
        const res = await fetch("/api/load-samples", { method: "POST" });
        const data = await res.json();
        if (data.status === "success") {
          showToast(data.message, "success");
          await fetchCandidates();
        } else {
          showToast("Failed to load sample CVs", "error");
        }
      } catch (err) {
        showToast("Error connecting to server", "error");
      } finally {
        isUploading.value = false;
      }
    };

    const exportMasterExcel = () => {
      if (candidates.value.length === 0) {
        showToast("No candidates in SQL database to export", "error");
        return;
      }
      let url = "/api/export/excel";
      if (filterStatus.value !== "ALL") {
        url += `?status=${encodeURIComponent(filterStatus.value)}`;
      }
      window.open(url, "_blank");
      showToast("Generating comprehensive 2-Sheet Excel export...", "success");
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
      toastMessage,
      toastType,
      shortlistedCount,
      interviewingCount,
      avgExperience,
      filteredCandidates,
      handleFileSelect,
      handleDrop,
      cancelScan,
      updateCandidateStatus,
      openDrawer,
      saveCandidate,
      deleteCandidate,
      clearAllCandidates,
      loadSampleCVs,
      exportMasterExcel,
      getScoreColor,
      getStatusBadgeStyle,
      getProfessionBadgeColor
    };
  }
}).mount("#app");
