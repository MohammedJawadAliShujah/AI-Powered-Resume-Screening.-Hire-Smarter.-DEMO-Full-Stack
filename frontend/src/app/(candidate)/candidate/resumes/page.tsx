"use client";

import React, { useState, useRef } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api-client";
import { 
  useResumes, 
  useUploadResume, 
  useDeleteResume, 
  useSetPrimaryResume,
  useATSScore
} from "@/hooks/useResumes";
import { formatDate, formatFileSize } from "@/lib/utils";
import ScoreGauge from "@/components/ui/ScoreGauge";
import { 
  Upload, 
  FileText, 
  Trash2, 
  CheckCircle2, 
  Plus, 
  Loader2, 
  FileCheck, 
  AlertTriangle,
  X,
  Sparkles,
  BookOpen,
  Info
} from "lucide-react";
import { toast } from "sonner";

export default function CandidateResumes() {
  const { data: resumes, isLoading } = useResumes();
  const uploadMutation = useUploadResume();
  const deleteMutation = useDeleteResume();
  const setPrimaryMutation = useSetPrimaryResume();
  
  const [selectedResumeId, setSelectedResumeId] = useState<string | null>(null);
  const [isDetailOpen, setIsDetailOpen] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Fetch ATS score breakdown for the selected resume
  const { data: atsScore, isLoading: isScoreLoading } = useATSScore(selectedResumeId || "");

  // Handlers for drag and drop
  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = async (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const file = e.dataTransfer.files[0];
      await uploadFile(file);
    }
  };

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      await uploadFile(file);
    }
  };

  const uploadFile = async (file: File) => {
    // Validations
    const allowedExtensions = ["pdf", "docx", "doc", "txt"];
    const ext = file.name.split(".").pop()?.toLowerCase();
    if (!ext || !allowedExtensions.includes(ext)) {
      toast.error("Invalid file type. Only PDF, DOCX, DOC, or TXT are allowed.");
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      toast.error("File is too large. Maximum size is 10 MB.");
      return;
    }

    uploadMutation.mutate({ file, setPrimary: resumes?.length === 0 });
  };

  const onUploadClick = () => {
    fileInputRef.current?.click();
  };

  const handleOpenDetail = (id: string) => {
    setSelectedResumeId(id);
    setIsDetailOpen(true);
  };

  const handleCloseDetail = () => {
    setIsDetailOpen(false);
    setSelectedResumeId(null);
  };

  if (isLoading) {
    return (
      <div className="flex justify-center items-center h-96">
        <Loader2 className="w-8 h-8 text-indigo-500 animate-spin" />
      </div>
    );
  }

  return (
    <div className="space-y-8 animate-fade-in">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-extrabold text-white">My Resumes</h1>
          <p className="text-slate-400 text-sm mt-1">
            Manage your uploaded resumes, check ATS compliance, and select a primary file for job applications.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* Upload Zone & Resumes List */}
        <div className="lg:col-span-8 space-y-6">
          
          {/* Upload Drop Zone */}
          <div
            onDragEnter={handleDrag}
            onDragOver={handleDrag}
            onDragLeave={handleDrag}
            onDrop={handleDrop}
            className={`border-2 border-dashed rounded-2xl p-8 text-center transition flex flex-col items-center justify-center cursor-pointer min-h-[200px] ${
              dragActive 
                ? "border-indigo-500 bg-indigo-500/5" 
                : "border-white/10 bg-white/[0.02] hover:bg-white/[0.04] hover:border-white/20"
            }`}
            onClick={onUploadClick}
          >
            <input
              type="file"
              ref={fileInputRef}
              onChange={handleFileChange}
              className="hidden"
              accept=".pdf,.docx,.doc,.txt"
            />
            {uploadMutation.isPending ? (
              <div className="space-y-2">
                <Loader2 className="w-10 h-10 text-indigo-500 animate-spin mx-auto" />
                <div className="text-sm font-semibold text-white">Analyzing & Parsing Resume...</div>
                <div className="text-xs text-slate-500">Generating ATS Score & Vector Embeddings</div>
              </div>
            ) : (
              <>
                <div className="w-12 h-12 rounded-full bg-indigo-500/10 flex items-center justify-center mb-4 border border-indigo-500/20">
                  <Upload className="w-6 h-6 text-indigo-400" />
                </div>
                <h3 className="text-base font-bold text-white mb-1">
                  Drag and drop your resume file here
                </h3>
                <p className="text-xs text-slate-400 mb-4">
                  or click to browse from your device
                </p>
                <div className="text-[10px] text-slate-500">
                  Supported formats: PDF, DOCX, DOC, TXT (Max 10 MB)
                </div>
              </>
            )}
          </div>

          {/* List of resumes */}
          <div className="space-y-4">
            <h2 className="font-extrabold text-lg text-white">Uploaded Files ({resumes?.length || 0})</h2>
            
            {resumes?.length === 0 ? (
              <div className="glass-card p-8 text-center text-slate-500 rounded-2xl">
                No resumes uploaded yet. Upload a file above to begin.
              </div>
            ) : (
              resumes?.map((resume) => (
                <div 
                  key={resume.id}
                  className={`glass-card p-5 rounded-2xl flex flex-col sm:flex-row sm:items-center justify-between gap-4 border transition ${
                    resume.is_primary ? "border-indigo-500/30 bg-indigo-500/[0.02]" : "border-white/5"
                  }`}
                >
                  <div className="flex items-start gap-4">
                    <div className="w-10 h-10 rounded-xl bg-indigo-500/10 flex items-center justify-center border border-indigo-500/20 shrink-0 mt-0.5">
                      <FileText className="w-5 h-5 text-indigo-400" />
                    </div>
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <h4 className="font-bold text-white text-sm truncate max-w-[200px] sm:max-w-[300px]">
                          {resume.file_name}
                        </h4>
                        {resume.is_primary && (
                          <span className="inline-flex items-center gap-0.5 px-2 py-0.5 rounded bg-indigo-600/10 text-[9px] font-bold text-indigo-400 border border-indigo-500/20 uppercase tracking-wider">
                            Primary
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-slate-400 mt-1">
                        {formatFileSize(resume.file_size)} &bull; Uploaded {formatDate(resume.created_at)}
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center gap-4 self-end sm:self-center">
                    {resume.ats_score !== undefined && (
                      <button 
                        onClick={() => handleOpenDetail(resume.id)}
                        className="text-right hover:opacity-80 transition cursor-pointer"
                      >
                        <div className="text-[10px] text-slate-500 font-bold">ATS Score</div>
                        <div className="text-sm font-extrabold text-indigo-400">{Math.round(resume.ats_score)}%</div>
                      </button>
                    )}

                    <div className="flex gap-2">
                      {!resume.is_primary && (
                        <button
                          onClick={() => setPrimaryMutation.mutate(resume.id)}
                          className="px-3 py-1.5 text-xs font-semibold text-slate-300 hover:text-white bg-white/5 border border-white/10 hover:bg-white/10 transition rounded-lg cursor-pointer"
                        >
                          Make Primary
                        </button>
                      )}
                      <button
                        onClick={() => handleOpenDetail(resume.id)}
                        className="px-3 py-1.5 text-xs font-semibold text-indigo-400 hover:text-indigo-300 bg-indigo-500/5 hover:bg-indigo-500/10 border border-indigo-500/10 transition rounded-lg cursor-pointer"
                      >
                        Breakdown
                      </button>
                      <button
                        onClick={() => deleteMutation.mutate(resume.id)}
                        className="p-1.5 text-red-400 hover:text-red-300 hover:bg-red-500/10 transition rounded-lg cursor-pointer"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Right Column - ATS score Breakdown Modal overlay */}
        {isDetailOpen && selectedResumeId && (
          <div className="fixed inset-0 z-50 bg-[#0a0a0f]/80 backdrop-blur-sm flex items-center justify-end p-0">
            <div className="w-full max-w-2xl h-full bg-[#0d0d14] border-l border-white/10 shadow-2xl flex flex-col p-6 overflow-y-auto animate-slide-up">
              
              {/* Header */}
              <div className="flex justify-between items-center mb-8 border-b border-white/5 pb-4">
                <div className="flex items-center gap-2">
                  <Sparkles className="w-5 h-5 text-indigo-400" />
                  <h2 className="font-extrabold text-xl text-white">ATS Score Report</h2>
                </div>
                <button
                  onClick={handleCloseDetail}
                  className="p-1 rounded-lg bg-white/5 hover:bg-white/10 transition text-slate-400 hover:text-white cursor-pointer"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              {isScoreLoading ? (
                <div className="flex-1 flex flex-col items-center justify-center gap-3">
                  <Loader2 className="w-8 h-8 text-indigo-500 animate-spin" />
                  <span className="text-sm text-slate-400">Compiling Report Data...</span>
                </div>
              ) : atsScore ? (
                <div className="space-y-8 flex-1">
                  
                  {/* Gauge Row */}
                  <div className="flex flex-col sm:flex-row items-center gap-6 bg-white/[0.02] p-6 rounded-2xl border border-white/5">
                    <ScoreGauge score={atsScore.ats_score} size="lg" label="" />
                    <div className="space-y-2 text-center sm:text-left">
                      <h3 className="font-extrabold text-lg text-white">Your ATS Compatibility</h3>
                      <p className="text-xs text-slate-400 max-w-md leading-relaxed">
                        This score estimates how well your resume conforms to applicant tracking system parser standards (readability, sections, keywords).
                      </p>
                    </div>
                  </div>

                  {/* Metrics details */}
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                    <div className="glass-card p-4 rounded-xl border border-white/5 text-center">
                      <div className="text-xs text-slate-500 font-bold uppercase tracking-wider mb-1">Completeness</div>
                      <div className="text-lg font-extrabold text-white">{Math.round(atsScore.completeness_score)}%</div>
                    </div>
                    <div className="glass-card p-4 rounded-xl border border-white/5 text-center">
                      <div className="text-xs text-slate-500 font-bold uppercase tracking-wider mb-1">Readability</div>
                      <div className="text-lg font-extrabold text-white">{Math.round(atsScore.readability_score)}%</div>
                    </div>
                    <div className="glass-card p-4 rounded-xl border border-white/5 text-center">
                      <div className="text-xs text-slate-500 font-bold uppercase tracking-wider mb-1">Keyword Density</div>
                      <div className="text-lg font-extrabold text-white">{Math.round(atsScore.keyword_density)}%</div>
                    </div>
                  </div>

                  {/* Sections detected */}
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
                    <div className="space-y-3">
                      <h4 className="font-bold text-sm text-white flex items-center gap-1.5">
                        <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                        Sections Found
                      </h4>
                      <div className="flex flex-wrap gap-2">
                        {atsScore.sections_found.length === 0 ? (
                          <span className="text-xs text-slate-500">None detected</span>
                        ) : (
                          atsScore.sections_found.map((sec, i) => (
                            <span key={i} className="px-2.5 py-1 rounded-lg bg-emerald-500/5 text-emerald-400 border border-emerald-500/10 text-[10px] font-semibold">
                              {sec}
                            </span>
                          ))
                        )}
                      </div>
                    </div>

                    <div className="space-y-3">
                      <h4 className="font-bold text-sm text-white flex items-center gap-1.5">
                        <AlertTriangle className="w-4 h-4 text-orange-400" />
                        Missing Sections
                      </h4>
                      <div className="flex flex-wrap gap-2">
                        {atsScore.sections_missing.length === 0 ? (
                          <span className="text-xs text-slate-500">All required sections found!</span>
                        ) : (
                          atsScore.sections_missing.map((sec, i) => (
                            <span key={i} className="px-2.5 py-1 rounded-lg bg-orange-500/5 text-orange-400 border border-orange-500/10 text-[10px] font-semibold">
                              {sec}
                            </span>
                          ))
                        )}
                      </div>
                    </div>
                  </div>

                  {/* Keyword Matches */}
                  <div className="space-y-3">
                    <h4 className="font-bold text-sm text-white flex items-center gap-1.5">
                      <BookOpen className="w-4 h-4 text-indigo-400" />
                      Key Keywords Extracted
                    </h4>
                    <div className="flex flex-wrap gap-2">
                      {atsScore.keyword_matches.length === 0 ? (
                        <span className="text-xs text-slate-500">None extracted. Add technical skills.</span>
                      ) : (
                        atsScore.keyword_matches.map((kw, i) => (
                          <span key={i} className="px-2.5 py-1 rounded-lg bg-indigo-500/5 text-indigo-400 border border-indigo-500/10 text-[10px] font-semibold">
                            {kw}
                          </span>
                        ))
                      )}
                    </div>
                  </div>

                  {/* Suggestions List */}
                  <div className="space-y-3">
                    <h4 className="font-bold text-sm text-white flex items-center gap-1.5">
                      <Info className="w-4 h-4 text-indigo-400" />
                      ATS Optimization Suggestions
                    </h4>
                    <ul className="space-y-2 bg-white/5 p-5 rounded-2xl border border-white/5">
                      {atsScore.suggestions.length === 0 ? (
                        <li className="text-xs text-slate-500 list-none text-center py-2">
                          Your resume is fully optimized!
                        </li>
                      ) : (
                        atsScore.suggestions.map((sug, i) => (
                          <li key={i} className="text-xs text-slate-300 leading-relaxed flex items-start gap-2">
                            <span className="text-indigo-400 mt-0.5">&bull;</span>
                            {sug}
                          </li>
                        ))
                      )}
                    </ul>
                  </div>

                </div>
              ) : (
                <div className="p-8 text-center text-slate-500">Report details could not be loaded.</div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
