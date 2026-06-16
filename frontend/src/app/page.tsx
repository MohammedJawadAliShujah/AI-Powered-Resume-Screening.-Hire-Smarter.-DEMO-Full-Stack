import Link from "next/link";
import { 
  Brain, 
  Upload, 
  Search, 
  BarChart3, 
  ShieldCheck, 
  Sparkles, 
  Users, 
  ArrowRight,
  TrendingUp,
  Cpu,
  Zap
} from "lucide-react";

export default function LandingPage() {
  return (
    <div className="relative min-h-screen flex flex-col overflow-hidden bg-[#0a0a0f] radial-glow">
      {/* Decorative Grid Background */}
      <div className="absolute inset-0 bg-[linear-gradient(to_right,rgba(255,255,255,0.02)_1px,transparent_1px),linear-gradient(to_bottom,rgba(255,255,255,0.02)_1px,transparent_1px)] bg-[size:4rem_4rem]" />
      
      {/* Header */}
      <header className="sticky top-0 z-50 w-full glass-panel border-b border-white/5 py-4 px-6 md:px-12 flex justify-between items-center">
        <Link href="/" className="flex items-center gap-2">
          <Brain className="w-8 h-8 text-indigo-500 animate-pulse" />
          <span className="font-extrabold text-xl tracking-tight bg-gradient-to-r from-white via-indigo-200 to-indigo-400 bg-clip-text text-transparent">
            ResumeAI
          </span>
        </Link>
        <div className="flex items-center gap-4">
          <Link 
            href="/auth/login" 
            className="text-sm font-semibold hover:text-indigo-400 transition"
          >
            Sign In
          </Link>
          <Link 
            href="/auth/register" 
            className="px-4 py-2 text-sm font-semibold text-white bg-indigo-600 rounded-lg hover:bg-indigo-500 transition shadow-[0_0_15px_rgba(99,102,241,0.4)]"
          >
            Get Started
          </Link>
        </div>
      </header>

      {/* Main content */}
      <main className="flex-1 max-w-7xl mx-auto px-6 md:px-12 py-16 md:py-24 z-10">
        
        {/* Hero Section */}
        <section className="text-center max-w-4xl mx-auto mb-24 animate-slide-up">
          <div className="inline-flex items-center gap-2 px-3 py-1 text-xs font-semibold text-indigo-400 bg-indigo-500/10 border border-indigo-500/20 rounded-full mb-6">
            <Sparkles className="w-3.5 h-3.5" />
            <span>Next-Generation ATS Screening</span>
          </div>
          
          <h1 className="text-5xl md:text-7xl font-extrabold tracking-tight mb-8 leading-tight">
            AI-Powered Resume Screening.{" "}
            <span className="bg-gradient-to-r from-indigo-400 via-purple-400 to-pink-400 bg-clip-text text-transparent">
              Hire Smarter.
            </span>
          </h1>
          
          <p className="text-lg md:text-xl text-slate-400 mb-10 max-w-2xl mx-auto">
            Automatically parse resume contents, extract candidates&apos; information, match skills, and calculate semantic similarity with 95% accuracy.
          </p>

          <div className="flex flex-col sm:flex-row justify-center gap-4">
            <Link 
              href="/auth/register?role=recruiter" 
              className="group inline-flex items-center justify-center gap-2 px-6 py-3 font-bold text-white bg-indigo-600 rounded-xl hover:bg-indigo-500 transition shadow-[0_0_20px_rgba(99,102,241,0.3)]"
            >
              Start as Recruiter
              <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition" />
            </Link>
            <Link 
              href="/auth/register?role=candidate" 
              className="inline-flex items-center justify-center px-6 py-3 font-bold bg-white/5 border border-white/10 rounded-xl hover:bg-white/10 transition"
            >
              Find Your Dream Job
            </Link>
          </div>
        </section>

        {/* Stats Row */}
        <section className="grid grid-cols-2 md:grid-cols-4 gap-4 md:gap-8 mb-28">
          {[
            { value: "10,000+", label: "Resumes Processed", icon: Upload },
            { value: "95%", label: "Matching Accuracy", icon: Cpu },
            { value: "80%", label: "Time Saved", icon: Zap },
            { value: "500+", label: "Top Tech Clients", icon: Users },
          ].map((stat, idx) => (
            <div key={idx} className="glass-card p-6 rounded-2xl text-center">
              <div className="w-10 h-10 rounded-xl bg-indigo-500/10 flex items-center justify-center mx-auto mb-4 border border-indigo-500/20">
                <stat.icon className="w-5 h-5 text-indigo-400" />
              </div>
              <div className="text-3xl font-extrabold text-white mb-2">{stat.value}</div>
              <div className="text-sm text-slate-400">{stat.label}</div>
            </div>
          ))}
        </section>

        {/* Features Grid */}
        <section className="mb-28">
          <div className="text-center mb-16">
            <h2 className="text-3xl md:text-5xl font-extrabold mb-4">Powerful Features</h2>
            <p className="text-slate-400 max-w-xl mx-auto">
              Everything recruiters and candidates need to streamline the modern hiring pipeline.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {[
              {
                title: "AI Resume Parsing",
                desc: "spaCy-powered natural language pipeline extracts education, skills, and work history instantly.",
                icon: Brain,
              },
              {
                title: "Semantic Similarity Match",
                desc: "Calculate semantic overlap using Hugging Face Sentence Transformers and PostgreSQL vector matching.",
                icon: Search,
              },
              {
                title: "Recruiter Dashboards",
                desc: "Beautiful, interactive analytics and charts tracking your candidate hiring funnel in real time.",
                icon: BarChart3,
              },
              {
                title: "ATS Compatibility Score",
                desc: "Detailed report for candidates analyzing resume completeness, readability, and missing keywords.",
                icon: Sparkles,
              },
              {
                title: "Hiring Pipeline Workflows",
                desc: "Easily transition applications through review, shortlist, and interview stages with secure RBAC workflows.",
                icon: Users,
              },
              {
                title: "Verification & Audit",
                desc: "Strict automated validators, security audits, and rate-limiting to protect sensitive CV storage.",
                icon: ShieldCheck,
              },
            ].map((feat, idx) => (
              <div key={idx} className="glass-card p-8 rounded-2xl relative overflow-hidden group">
                <div className="absolute top-0 left-0 w-full h-[2px] bg-gradient-to-r from-transparent via-indigo-500 to-transparent opacity-0 group-hover:opacity-100 transition-opacity" />
                <div className="w-12 h-12 rounded-xl bg-indigo-500/10 flex items-center justify-center mb-6 border border-indigo-500/20">
                  <feat.icon className="w-6 h-6 text-indigo-400" />
                </div>
                <h3 className="text-xl font-bold text-white mb-3">{feat.title}</h3>
                <p className="text-slate-400 leading-relaxed text-sm">{feat.desc}</p>
              </div>
            ))}
          </div>
        </section>

        {/* How It Works */}
        <section className="mb-16">
          <div className="text-center mb-16">
            <h2 className="text-3xl md:text-5xl font-extrabold mb-4">How It Works</h2>
            <p className="text-slate-400 max-w-xl mx-auto">
              Get matched and start scheduling interviews in minutes.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-12 relative">
            {[
              {
                step: "01",
                title: "Upload & Parse",
                desc: "Candidates upload PDF/DOCX resumes. The AI pipeline extracts profiles and checks completeness.",
              },
              {
                step: "02",
                title: "Match & Calculate",
                desc: "The system generates vector embeddings of resumes and matches them against active job requirements.",
              },
              {
                step: "03",
                title: "Shortlist & Hire",
                desc: "Recruiters view top-ranked candidates, read AI summaries, add notes, and trigger invitations.",
              },
            ].map((step, idx) => (
              <div key={idx} className="relative flex flex-col items-center text-center p-4">
                <div className="text-6xl font-black text-indigo-500/10 mb-4">{step.step}</div>
                <h3 className="text-xl font-bold text-white mb-3">{step.title}</h3>
                <p className="text-slate-400 text-sm leading-relaxed">{step.desc}</p>
              </div>
            ))}
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="w-full border-t border-white/5 py-8 text-center text-sm text-slate-500 bg-[#07070a] z-10">
        <p>&copy; {new Date().getFullYear()} ResumeAI Inc. All rights reserved.</p>
      </footer>
    </div>
  );
}
