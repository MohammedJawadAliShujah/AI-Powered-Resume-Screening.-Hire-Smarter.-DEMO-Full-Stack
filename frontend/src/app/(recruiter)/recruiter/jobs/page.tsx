"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { 
  useJobs, 
  useCreateJob, 
  useUpdateJob, 
  useDeleteJob,
  usePublishJob,
  useCloseJob
} from "@/hooks/useJobs";
import { useAuth } from "@/contexts/AuthContext";
import { formatDate } from "@/lib/utils";
import { 
  Plus, 
  Trash2, 
  Eye, 
  X, 
  Briefcase, 
  Users, 
  Calendar,
  Loader2,
  Sparkles,
  CheckCircle,
  XCircle,
  Archive,
  BookOpen
} from "lucide-react";
import { toast } from "sonner";
import type { Job } from "@/types";

export default function RecruiterJobs() {
  const { user } = useAuth();
  
  // Job list state
  const { data: jobList, isLoading } = useJobs({
    page: 1,
    size: 50,
  });

  const createMutation = useCreateJob();
  const updateMutation = useUpdateJob();
  const deleteMutation = useDeleteJob();
  const publishMutation = usePublishJob();
  const closeMutation = useCloseJob();

  // Create Job modal state
  const [modalOpen, setModalOpen] = useState(false);
  const [editingJobId, setEditingJobId] = useState<string | null>(null);

  // Form states
  const [title, setTitle] = useState("");
  const [company, setCompany] = useState("");
  const [location, setLocation] = useState("");
  const [employmentType, setEmploymentType] = useState("full_time");
  const [experienceLevel, setExperienceLevel] = useState("mid_level");
  const [minYears, setMinYears] = useState("");
  const [maxYears, setMaxYears] = useState("");
  const [salaryMin, setSalaryMin] = useState("");
  const [salaryMax, setSalaryMax] = useState("");
  const [isRemote, setIsRemote] = useState(false);
  const [description, setDescription] = useState("");
  
  // Skills lists
  const [reqSkillInput, setReqSkillInput] = useState("");
  const [requiredSkills, setRequiredSkills] = useState<string[]>([]);
  const [prefSkillInput, setPrefSkillInput] = useState("");
  const [preferredSkills, setPreferredSkills] = useState<string[]>([]);

  const handleOpenCreateModal = () => {
    setEditingJobId(null);
    setTitle("");
    setCompany(user?.full_name ? `${user.full_name}'s Org` : "");
    setLocation("");
    setEmploymentType("full_time");
    setExperienceLevel("mid_level");
    setMinYears("");
    setMaxYears("");
    setSalaryMin("");
    setSalaryMax("");
    setIsRemote(false);
    setDescription("");
    setRequiredSkills([]);
    setPreferredSkills([]);
    setModalOpen(true);
  };

  const handleOpenEditModal = (job: Job) => {
    setEditingJobId(job.id);
    setTitle(job.title || "");
    setCompany(job.company || "");
    setLocation(job.location || "");
    setEmploymentType(job.employment_type || "full_time");
    setExperienceLevel(job.experience_level || "mid_level");
    setMinYears(job.min_experience_years !== undefined ? String(job.min_experience_years) : "");
    setMaxYears(job.max_experience_years !== undefined ? String(job.max_experience_years) : "");
    setSalaryMin(job.salary_min !== undefined ? String(job.salary_min) : "");
    setSalaryMax(job.salary_max !== undefined ? String(job.salary_max) : "");
    setIsRemote(!!job.is_remote);
    setDescription(job.description || "");
    setRequiredSkills(job.required_skills || []);
    setPreferredSkills(job.preferred_skills || []);
    setModalOpen(true);
  };

  const handleAddRequiredSkill = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && reqSkillInput.trim()) {
      e.preventDefault();
      if (!requiredSkills.includes(reqSkillInput.trim())) {
        setRequiredSkills([...requiredSkills, reqSkillInput.trim()]);
      }
      setReqSkillInput("");
    }
  };

  const handleRemoveRequiredSkill = (skill: string) => {
    setRequiredSkills(requiredSkills.filter((s) => s !== skill));
  };

  const handleAddPreferredSkill = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && prefSkillInput.trim()) {
      e.preventDefault();
      if (!preferredSkills.includes(prefSkillInput.trim())) {
        setPreferredSkills([...preferredSkills, prefSkillInput.trim()]);
      }
      setPrefSkillInput("");
    }
  };

  const handleRemovePreferredSkill = (skill: string) => {
    setPreferredSkills(preferredSkills.filter((s) => s !== skill));
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    const payload = {
      title,
      description,
      company,
      location: location || undefined,
      employment_type: employmentType || undefined,
      experience_level: experienceLevel || undefined,
      min_experience_years: minYears ? parseFloat(minYears) : undefined,
      max_experience_years: maxYears ? parseFloat(maxYears) : undefined,
      salary_min: salaryMin ? parseInt(salaryMin) : undefined,
      salary_max: salaryMax ? parseInt(salaryMax) : undefined,
      is_remote: isRemote,
      required_skills: requiredSkills,
      preferred_skills: preferredSkills,
    };

    if (editingJobId) {
      updateMutation.mutate(
        { id: editingJobId, data: payload },
        {
          onSuccess: () => setModalOpen(false),
        }
      );
    } else {
      createMutation.mutate(payload, {
        onSuccess: () => setModalOpen(false),
      });
    }
  };

  if (isLoading) {
    return (
      <div className="flex justify-center items-center h-96">
        <Loader2 className="w-8 h-8 text-indigo-500 animate-spin" />
      </div>
    );
  }

  const items = jobList?.items || [];

  return (
    <div className="space-y-8 animate-fade-in">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-extrabold text-white">Job Postings</h1>
          <p className="text-slate-400 text-sm mt-1">
            Create drafts, publish jobs, and view applicant ranking summaries.
          </p>
        </div>
        <button
          onClick={handleOpenCreateModal}
          className="flex items-center gap-2 px-4 py-2.5 bg-indigo-600 hover:bg-indigo-500 transition font-bold text-sm text-white rounded-xl shadow-[0_0_15px_rgba(99,102,241,0.3)] cursor-pointer"
        >
          <Plus className="w-4 h-4" />
          Create Job
        </button>
      </div>

      {/* Jobs table list */}
      <div className="glass-card rounded-2xl border border-white/5 overflow-hidden">
        {items.length === 0 ? (
          <div className="p-12 text-slate-500 text-center">No jobs created yet. Click &apos;Create Job&apos; to begin.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm text-slate-300">
              <thead className="border-b border-white/5 bg-white/[0.01] text-xs font-bold text-slate-400 uppercase tracking-wider">
                <tr>
                  <th className="p-6">Job Details</th>
                  <th className="p-6">Status</th>
                  <th className="p-6">Applicants</th>
                  <th className="p-6">Posted Date</th>
                  <th className="p-6 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {items.map((job) => (
                  <tr key={job.id} className="hover:bg-white/[0.005] transition">
                    
                    <td className="p-6">
                      <div className="font-bold text-white text-base">{job.title}</div>
                      <div className="text-xs text-slate-500 mt-1">{job.company} &bull; {job.location || "On-site"}</div>
                    </td>

                    <td className="p-6">
                      <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-bold border capitalize ${
                        job.status === "active" 
                          ? "text-green-400 bg-green-500/10 border-green-500/20" 
                          : job.status === "draft" 
                          ? "text-slate-400 bg-slate-500/10 border-slate-500/20"
                          : "text-red-400 bg-red-500/10 border-red-500/20"
                      }`}>
                        {job.status}
                      </span>
                    </td>

                    <td className="p-6">
                      <div className="flex items-center gap-1 text-slate-200 font-bold">
                        <Users className="w-4 h-4 text-slate-500" />
                        {job.application_count || 0}
                      </div>
                    </td>

                    <td className="p-6 text-xs text-slate-500">
                      {formatDate(job.created_at)}
                    </td>

                    <td className="p-6 text-right space-x-2">
                      <Link
                        href={`/recruiter/jobs/${job.id}/applicants`}
                        className="inline-flex items-center gap-1 px-3 py-1.5 text-xs font-bold text-indigo-400 hover:text-indigo-300 bg-indigo-500/5 hover:bg-indigo-500/10 border border-indigo-500/10 transition rounded-lg"
                      >
                        <Eye className="w-3.5 h-3.5" /> Candidates
                      </Link>
                      
                      <button
                        onClick={() => handleOpenEditModal(job)}
                        className="px-3 py-1.5 text-xs font-bold text-slate-300 hover:text-white bg-white/5 border border-white/10 hover:bg-white/10 transition rounded-lg cursor-pointer"
                      >
                        Edit
                      </button>

                      {job.status === "draft" && (
                        <button
                          onClick={() => publishMutation.mutate(job.id)}
                          className="px-3 py-1.5 text-xs font-bold text-emerald-400 hover:text-emerald-300 bg-emerald-500/5 hover:bg-emerald-500/10 border border-emerald-500/10 transition rounded-lg cursor-pointer"
                        >
                          Publish
                        </button>
                      )}

                      {job.status === "active" && (
                        <button
                          onClick={() => closeMutation.mutate(job.id)}
                          className="px-3 py-1.5 text-xs font-bold text-red-400 hover:text-red-300 bg-red-500/5 hover:bg-red-500/10 border border-red-500/10 transition rounded-lg cursor-pointer"
                        >
                          Close
                        </button>
                      )}

                      <button
                        onClick={() => {
                          if (confirm("Are you sure you want to delete this job posting?")) {
                            deleteMutation.mutate(job.id);
                          }
                        }}
                        className="p-1.5 text-red-400 hover:text-red-300 hover:bg-red-500/10 transition rounded-lg cursor-pointer align-middle"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </td>

                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Create / Edit Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 bg-[#0a0a0f]/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-2xl max-h-[90vh] bg-[#0d0d14] border border-white/10 rounded-2xl shadow-2xl flex flex-col p-6 overflow-hidden animate-slide-up">
            
            {/* Header */}
            <div className="flex justify-between items-center mb-6 border-b border-white/5 pb-4 shrink-0">
              <div className="flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-indigo-400" />
                <h2 className="font-extrabold text-lg text-white">
                  {editingJobId ? "Edit Job Posting" : "Create Job Posting"}
                </h2>
              </div>
              <button
                onClick={() => setModalOpen(false)}
                className="p-1 rounded-lg bg-white/5 hover:bg-white/10 transition text-slate-400 hover:text-white cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Form Scrollable Area */}
            <form onSubmit={handleSubmit} className="space-y-6 flex-1 overflow-y-auto pr-1">
              
              {/* Row 1 */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Job Title</label>
                  <input
                    type="text"
                    required
                    placeholder="e.g. Senior Software Engineer"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    className="w-full px-4 py-2.5 bg-white/5 border border-white/10 rounded-xl text-white focus:outline-none focus:border-indigo-500 transition text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Company Name</label>
                  <input
                    type="text"
                    required
                    placeholder="e.g. Acme Corp"
                    value={company}
                    onChange={(e) => setCompany(e.target.value)}
                    className="w-full px-4 py-2.5 bg-white/5 border border-white/10 rounded-xl text-white focus:outline-none focus:border-indigo-500 transition text-sm"
                  />
                </div>
              </div>

              {/* Row 2 */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Location</label>
                  <input
                    type="text"
                    placeholder="e.g. San Francisco, CA"
                    value={location}
                    onChange={(e) => setLocation(e.target.value)}
                    className="w-full px-4 py-2.5 bg-white/5 border border-white/10 rounded-xl text-white focus:outline-none focus:border-indigo-500 transition text-sm"
                  />
                </div>
                <div className="flex items-center gap-2 h-full pt-8">
                  <input
                    type="checkbox"
                    id="isRemote"
                    checked={isRemote}
                    onChange={(e) => setIsRemote(e.target.checked)}
                    className="w-4 h-4 rounded border-white/10 bg-white/5 text-indigo-600 focus:ring-indigo-500"
                  />
                  <label htmlFor="isRemote" className="text-sm font-semibold text-slate-300">
                    This is a remote position
                  </label>
                </div>
              </div>

              {/* Row 3 */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Employment Type</label>
                  <select
                    value={employmentType}
                    onChange={(e) => setEmploymentType(e.target.value)}
                    className="w-full px-4 py-2.5 bg-[#0d0d14] border border-white/10 rounded-xl text-white focus:outline-none focus:border-indigo-500 transition text-sm"
                  >
                    <option value="full_time">Full Time</option>
                    <option value="part_time">Part Time</option>
                    <option value="contract">Contract</option>
                    <option value="internship">Internship</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Experience Level</label>
                  <select
                    value={experienceLevel}
                    onChange={(e) => setExperienceLevel(e.target.value)}
                    className="w-full px-4 py-2.5 bg-[#0d0d14] border border-white/10 rounded-xl text-white focus:outline-none focus:border-indigo-500 transition text-sm"
                  >
                    <option value="entry_level">Entry Level</option>
                    <option value="mid_level">Mid Level</option>
                    <option value="senior_level">Senior Level</option>
                    <option value="lead_executive">Lead / Executive</option>
                  </select>
                </div>
              </div>

              {/* Row 4 - Years of Experience & Salary */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Min Exp (Yrs)</label>
                  <input
                    type="number"
                    step="0.5"
                    placeholder="0"
                    value={minYears}
                    onChange={(e) => setMinYears(e.target.value)}
                    className="w-full px-4 py-2.5 bg-white/5 border border-white/10 rounded-xl text-white focus:outline-none focus:border-indigo-500 transition text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Max Exp (Yrs)</label>
                  <input
                    type="number"
                    step="0.5"
                    placeholder="10"
                    value={maxYears}
                    onChange={(e) => setMaxYears(e.target.value)}
                    className="w-full px-4 py-2.5 bg-white/5 border border-white/10 rounded-xl text-white focus:outline-none focus:border-indigo-500 transition text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Min Salary ($)</label>
                  <input
                    type="number"
                    placeholder="60000"
                    value={salaryMin}
                    onChange={(e) => setSalaryMin(e.target.value)}
                    className="w-full px-4 py-2.5 bg-white/5 border border-white/10 rounded-xl text-white focus:outline-none focus:border-indigo-500 transition text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Max Salary ($)</label>
                  <input
                    type="number"
                    placeholder="120000"
                    value={salaryMax}
                    onChange={(e) => setSalaryMax(e.target.value)}
                    className="w-full px-4 py-2.5 bg-white/5 border border-white/10 rounded-xl text-white focus:outline-none focus:border-indigo-500 transition text-sm"
                  />
                </div>
              </div>

              {/* Skills inputs */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Required Skills (Enter to Add)</label>
                  <input
                    type="text"
                    placeholder="Add skill..."
                    value={reqSkillInput}
                    onChange={(e) => setReqSkillInput(e.target.value)}
                    onKeyDown={handleAddRequiredSkill}
                    className="w-full px-4 py-2.5 bg-white/5 border border-white/10 rounded-xl text-white focus:outline-none focus:border-indigo-500 transition text-sm"
                  />
                  <div className="flex flex-wrap gap-1.5 mt-3">
                    {requiredSkills.map((skill, i) => (
                      <span key={i} className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 text-[10px] font-semibold">
                        {skill}
                        <button type="button" onClick={() => handleRemoveRequiredSkill(skill)}>
                          <X className="w-3 h-3 hover:text-white" />
                        </button>
                      </span>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Preferred Skills (Enter to Add)</label>
                  <input
                    type="text"
                    placeholder="Add skill..."
                    value={prefSkillInput}
                    onChange={(e) => setPrefSkillInput(e.target.value)}
                    onKeyDown={handleAddPreferredSkill}
                    className="w-full px-4 py-2.5 bg-white/5 border border-white/10 rounded-xl text-white focus:outline-none focus:border-indigo-500 transition text-sm"
                  />
                  <div className="flex flex-wrap gap-1.5 mt-3">
                    {preferredSkills.map((skill, i) => (
                      <span key={i} className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded bg-purple-500/10 text-purple-400 border border-purple-500/20 text-[10px] font-semibold">
                        {skill}
                        <button type="button" onClick={() => handleRemovePreferredSkill(skill)}>
                          <X className="w-3 h-3 hover:text-white" />
                        </button>
                      </span>
                    ))}
                  </div>
                </div>
              </div>

              {/* Description */}
              <div>
                <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Job Description</label>
                <textarea
                  required
                  placeholder="Detail the job requirements, daily tasks, and company information..."
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  className="w-full px-4 py-2.5 bg-white/5 border border-white/10 rounded-xl text-white focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500/30 transition text-sm min-h-[150px]"
                />
              </div>

              {/* Actions */}
              <div className="flex justify-end gap-3 shrink-0 pt-2">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="px-5 py-2.5 bg-white/5 hover:bg-white/10 border border-white/10 rounded-xl font-bold text-sm text-white transition cursor-pointer"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={createMutation.isPending || updateMutation.isPending}
                  className="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-500 disabled:bg-indigo-600/50 rounded-xl font-bold text-sm text-white transition flex items-center gap-2 cursor-pointer shadow-[0_0_15px_rgba(99,102,241,0.2)]"
                >
                  {createMutation.isPending || updateMutation.isPending ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Saving...
                    </>
                  ) : (
                    "Save Posting"
                  )}
                </button>
              </div>

            </form>
          </div>
        </div>
      )}
    </div>
  );
}
