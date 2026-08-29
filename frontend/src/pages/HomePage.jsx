import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { verticalsAPI, academicConfigAPI } from '../lib/api';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Loader2, GraduationCap, BookOpen, Wrench, Building2, Download } from 'lucide-react';

const VERTICAL_ICONS = {
  'Engineering College': GraduationCap,
  'Diploma College': BookOpen,
  'ITI College': Wrench,
};

export default function HomePage() {
  const navigate = useNavigate();
  const [verticals, setVerticals] = useState([]);
  const [academicConfig, setAcademicConfig] = useState(null);
  const [loading, setLoading] = useState(true);
  const [installPrompt, setInstallPrompt] = useState(null);
  const [showInstallBanner, setShowInstallBanner] = useState(false);

  useEffect(() => {
    const handler = (e) => {
      e.preventDefault();
      setInstallPrompt(e);
      setShowInstallBanner(true);
    };
    window.addEventListener('beforeinstallprompt', handler);
    return () => window.removeEventListener('beforeinstallprompt', handler);
  }, []);

  const handleInstall = async () => {
    if (!installPrompt) return;
    installPrompt.prompt();
    const result = await installPrompt.userChoice;
    if (result.outcome === 'accepted') {
      setShowInstallBanner(false);
    }
    setInstallPrompt(null);
  };

  useEffect(() => {
    const load = async () => {
      try {
        const [vRes, aRes] = await Promise.all([
          verticalsAPI.getActive(),
          academicConfigAPI.get(),
        ]);
        setVerticals(vRes.data);
        setAcademicConfig(aRes.data);
      } catch { /* silent */ }
      finally { setLoading(false); }
    };
    load();
  }, []);

  const handleSelect = (vertical) => {
    localStorage.setItem('sgi_selected_vertical', JSON.stringify(vertical));
    navigate('/login');
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-stone-50">
        <Loader2 className="h-8 w-8 animate-spin text-[#A81818]" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-stone-50 flex flex-col" data-testid="home-page">
      {/* Install App Banner */}
      {showInstallBanner && (
        <div className="bg-[#A81818] text-white px-4 py-2.5 flex items-center justify-between animate-fade-in">
          <div className="flex items-center gap-3">
            <img src="/sgi-shield.png" alt="SGI" className="h-8 w-8 rounded" />
            <div>
              <p className="text-sm font-medium">Install SGI Attendance App</p>
              <p className="text-[10px] text-white/70">Quick access from your home screen</p>
            </div>
          </div>
          <div className="flex gap-2">
            <Button size="sm" className="bg-white text-[#A81818] hover:bg-white/90 text-xs h-7 px-3" onClick={handleInstall} data-testid="install-app-btn">
              <Download className="h-3 w-3 mr-1" /> Install
            </Button>
            <button className="text-white/60 hover:text-white text-xs" onClick={() => setShowInstallBanner(false)}>✕</button>
          </div>
        </div>
      )}

      {/* Header */}
      <header className="bg-white border-b shadow-sm">
        <div className="max-w-6xl mx-auto px-4 py-3 flex items-center gap-4">
          <img src="/sgi-shield.png" alt="SGI" className="h-14 w-auto" />
          <div>
            <h1 className="text-lg sm:text-xl font-bold text-stone-800 leading-tight">Sanjay Ghodawat Institute</h1>
            <p className="text-xs text-stone-500">Approved by AICTE, New Delhi &middot; Recognized by DTE, Mumbai</p>
          </div>
          {academicConfig?.is_configured && (
            <div className="ml-auto hidden sm:block text-right">
              <p className="text-xs text-stone-400">Academic Year</p>
              <p className="text-sm font-semibold text-[#A81818]">{academicConfig.academic_year_label}</p>
            </div>
          )}
        </div>
      </header>

      {/* Banner */}
      <div className="relative bg-[#A81818] text-white overflow-hidden">
        <div className="absolute inset-0 opacity-10" style={{ backgroundImage: 'url(/sgi-banner.jpg)', backgroundSize: 'cover', backgroundPosition: 'center' }} />
        <div className="relative max-w-6xl mx-auto px-4 py-10 sm:py-14 text-center">
          <h2 className="text-2xl sm:text-3xl lg:text-4xl font-bold leading-tight">Attendance Management System</h2>
          <p className="mt-2 text-white/80 text-sm sm:text-base max-w-xl mx-auto">
            Comprehensive attendance tracking, syllabus monitoring, and feedback management for all institutes
          </p>
          {academicConfig?.is_configured && (
            <div className="mt-3 inline-block bg-white/15 backdrop-blur-sm rounded-lg px-4 py-1.5 text-sm">
              Academic Year: <strong>{academicConfig.academic_year_label}</strong>
            </div>
          )}
        </div>
      </div>

      {/* Vertical Selection */}
      <main className="flex-1 max-w-5xl mx-auto px-4 py-10 w-full">
        <div className="text-center mb-8">
          <h3 className="text-lg sm:text-xl font-semibold text-stone-700">Select Your Institute</h3>
          <p className="text-sm text-stone-500 mt-1">Choose the college or institute to continue</p>
        </div>

        {verticals.length > 0 ? (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 max-w-3xl mx-auto">
            {verticals.map((v) => {
              const Icon = VERTICAL_ICONS[v.name] || Building2;
              return (
                <Card
                  key={v.id}
                  className="cursor-pointer hover:shadow-lg hover:border-[#A81818]/40 transition-all duration-200 group border-2 border-transparent hover:scale-[1.02]"
                  onClick={() => handleSelect(v)}
                  data-testid={`vertical-card-${v.id}`}
                >
                  <CardContent className="p-6 text-center">
                    <div className="mx-auto w-16 h-16 rounded-2xl bg-red-50 flex items-center justify-center mb-4 group-hover:bg-[#A81818] transition-colors">
                      <Icon className="h-8 w-8 text-[#A81818] group-hover:text-white transition-colors" />
                    </div>
                    <h4 className="font-bold text-stone-800 text-base">{v.name}</h4>
                    {v.description && <p className="text-xs text-stone-500 mt-1.5 line-clamp-2">{v.description}</p>}
                    <div className="mt-3 text-xs font-medium text-[#A81818] opacity-0 group-hover:opacity-100 transition-opacity">
                      Click to continue →
                    </div>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        ) : (
          <div className="text-center py-12 text-stone-400">
            <Building2 className="h-16 w-16 mx-auto mb-3 opacity-30" />
            <p className="text-lg font-medium text-stone-500">No institutes configured yet</p>
            <p className="text-sm mt-1">Super Admin needs to set up academic year and add institute verticals.</p>
            <button
              onClick={() => navigate('/login')}
              className="mt-4 text-[#A81818] hover:underline text-sm font-medium"
              data-testid="admin-login-link"
            >
              Super Admin Login →
            </button>
          </div>
        )}

        {/* Super Admin quick access */}
        {verticals.length > 0 && (
          <div className="text-center mt-8">
            <button
              onClick={() => {
                localStorage.removeItem('sgi_selected_vertical');
                navigate('/login');
              }}
              className="text-stone-400 hover:text-[#A81818] text-xs hover:underline transition-colors"
              data-testid="super-admin-link"
            >
              Super Admin Login
            </button>
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="bg-white border-t py-3 text-center text-xs text-stone-400">
        Sanjay Ghodawat Institute, Kolhapur &middot; Attendance Management System
      </footer>
    </div>
  );
}
