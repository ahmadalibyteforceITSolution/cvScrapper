// HR TalentHub Vue 3 Application
const { createApp, ref, computed, onMounted } = Vue;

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

    const selectedCandidate = ref(null);
    const editSkillsString = ref("");

    const toastMessage = ref("");
    const toastType = ref("success");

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
    const shortlistedCount = computed(() => {
      return candidates.value.filter(c => c.status === "Shortlisted").length;
    });

    const interviewingCount = computed(() => {
      return candidates.value.filter(c => c.status === "Interviewing").length;
    });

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
        // Query match
        const nameMatch = (c.name || "").toLowerCase().includes(q);
        const titleMatch = (c.title || "").toLowerCase().includes(q);
        const profMatch = (c.profession || "").toLowerCase().includes(q);
        const emailMatch = (c.email || "").toLowerCase().includes(q);
        const locMatch = (c.location || "").toLowerCase().includes(q);
        const skillsMatch = (c.skills || []).some(s => s.toLowerCase().includes(q));
        const passQuery = !q || nameMatch || titleMatch || profMatch || emailMatch || locMatch || skillsMatch;

        // Profession filter
        const passProf = (prof === "ALL") || (c.profession === prof);

        // Status match
        const passStatus = (status === "ALL") || (c.status === status);

        // Experience match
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

    // File Upload Handling
    const handleFileSelect = (e) => {
      if (e.target.files.length > 0) {
        uploadFiles(e.target.files);
      }
    };

    const handleDrop = (e) => {
      isDragging.value = false;
      if (e.dataTransfer.files.length > 0) {
        uploadFiles(e.dataTransfer.files);
      }
    };

    const uploadFiles = async (fileList) => {
      const formData = new FormData();
      let validCount = 0;

      for (let i = 0; i < fileList.length; i++) {
        const ext = fileList[i].name.split('.').pop().toLowerCase();
        if (['pdf', 'docx', 'doc', 'txt'].includes(ext)) {
          formData.append("files", fileList[i]);
          validCount++;
        }
      }

      if (validCount === 0) {
        showToast("Please upload PDF, DOCX, or TXT files", "error");
        return;
      }

      isUploading.value = true;
      uploadStatusMessage.value = `Scraping & storing ${validCount} CV${validCount > 1 ? 's' : ''} into SQL database...`;

      try {
        const res = await fetch("/api/upload", {
          method: "POST",
          body: formData
        });
        const result = await res.json();

        if (res.ok && result.status === "success") {
          showToast(`Successfully scraped and stored ${result.processed_count} candidate(s)!`, "success");
          await fetchCandidates();
        } else {
          showToast(result.detail || "Error during upload", "error");
        }
      } catch (err) {
        console.error("Upload error:", err);
        showToast("Network error during upload", "error");
      } finally {
        isUploading.value = false;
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

    const exportMasterExcel = () => {
      if (candidates.value.length === 0) {
        showToast("No candidates to export", "error");
        return;
      }
      let url = "/api/export/excel";
      if (filterStatus.value !== "ALL") {
        url += `?status=${encodeURIComponent(filterStatus.value)}`;
      }
      window.open(url, "_blank");
      showToast("Generating and downloading Master Excel sheet...", "success");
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
      }, 3500);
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
      updateCandidateStatus,
      openDrawer,
      saveCandidate,
      deleteCandidate,
      clearAllCandidates,
      exportMasterExcel,
      getScoreColor,
      getStatusBadgeStyle,
      getProfessionBadgeColor
    };
  }
}).mount("#app");
