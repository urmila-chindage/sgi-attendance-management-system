import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { toast } from 'sonner';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { 
  GraduationCap, 
  Users, 
  BookOpen, 
  UserCircle, 
  Shield,
  Eye,
  EyeOff,
  Loader2,
} from 'lucide-react';

const ROLES = [
  { id: 'principal', label: 'Principal', icon: Shield, color: 'text-red-700' },
  { id: 'hod', label: 'HOD', icon: Users, color: 'text-amber-600' },
  { id: 'lecturer', label: 'Lecturer', icon: BookOpen, color: 'text-blue-600' },
  { id: 'student', label: 'Student', icon: GraduationCap, color: 'text-emerald-600' },
  { id: 'parent', label: 'Parent', icon: UserCircle, color: 'text-purple-600' },
];

export default function LoginPage() {
  const [activeRole, setActiveRole] = useState('principal');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  
  const { login } = useAuth();
  const navigate = useNavigate();

  // Get selected vertical from localStorage
  const selectedVertical = (() => {
    try { return JSON.parse(localStorage.getItem('sgi_selected_vertical')); }
    catch { return null; }
  })();

  const handleLogin = async (e) => {
    e.preventDefault();
    setIsLoading(true);

    try {
      await login({ email, password, role: activeRole, vertical_id: selectedVertical?.id || undefined });
      toast.success('Login successful!');
      navigate('/dashboard');
    } catch (error) {
      toast.error(error.message || 'Invalid credentials');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex">
      {/* Left Side - Hero Image */}
      <div className="hidden lg:flex lg:w-1/2 login-hero relative">
        <div className="absolute inset-0 bg-gradient-to-b from-black/40 via-transparent to-[#A81818]/70" />
        <div className="relative z-10 flex flex-col justify-between p-12 text-white">
          <div>
            <img 
              src="/sgi-shield.png" 
              alt="SGI Logo" 
              className="h-20 w-auto mb-6 bg-white rounded-lg p-2"
            />
            <h1 className="font-heading text-4xl font-bold mb-2">
              Sanjay Ghodawat Institute
            </h1>
            <p className="text-lg text-white/80">
              Attendance Management System
            </p>
            {selectedVertical && (
              <div className="mt-3 inline-block bg-white/15 backdrop-blur-sm rounded-lg px-4 py-1.5 text-sm">
                {selectedVertical.name}
              </div>
            )}
          </div>
          
          <div className="space-y-6">
            <div className="glass rounded-xl p-6">
              <h3 className="font-semibold text-lg mb-2">Institute Address</h3>
              <p className="text-sm text-white/90">
                Gat No 582, A/P. Atigre<br />
                Taluka: Hatkanangale, Dist - Kolhapur<br />
                PIN Code - 416118, Maharashtra, INDIA
              </p>
              <p className="text-sm text-white/90 mt-2">
                Phone: 0230 - 2463800<br />
                Email: info@sginstitute.in
              </p>
            </div>
            
            <div className="text-sm text-white/70">
              &copy; 2024 Sanjay Ghodawat Institute. All rights reserved.
            </div>
          </div>
        </div>
      </div>

      {/* Right Side - Login Form */}
      <div className="w-full lg:w-1/2 flex items-center justify-center p-8 bg-stone-50">
        <div className="w-full max-w-md space-y-8 animate-fade-in">
          {/* Mobile Logo */}
          <div className="lg:hidden text-center mb-8">
            <img 
              src="/sgi-shield.png" 
              alt="SGI Logo" 
              className="h-16 w-auto mx-auto mb-4"
            />
            <h1 className="font-heading text-2xl font-bold text-stone-800">
              Sanjay Ghodawat Institute
            </h1>
            {selectedVertical && (
              <p className="text-sm text-[#A81818] font-medium mt-1">{selectedVertical.name}</p>
            )}
          </div>

          <Card className="border-stone-200 shadow-lg">
            <CardHeader className="space-y-1 pb-4">
              <CardTitle className="font-heading text-2xl text-center">Welcome Back</CardTitle>
              <CardDescription className="text-center">
                {selectedVertical ? (
                  <>
                    <span className="font-medium text-[#A81818]">{selectedVertical.name}</span>
                    <span className="mx-1">&middot;</span>
                    Select your role and login
                  </>
                ) : (
                  'Select your role and login to continue'
                )}
              </CardDescription>
            </CardHeader>
            <CardContent>
              <Tabs value={activeRole} onValueChange={(val) => { setActiveRole(val); setEmail(''); setPassword(''); }} className="w-full">
                <TabsList className="grid grid-cols-5 h-auto p-1 bg-stone-100">
                  {ROLES.map((role) => (
                    <TabsTrigger
                      key={role.id}
                      value={role.id}
                      data-testid={`role-tab-${role.id}`}
                      className="flex flex-col items-center gap-1 py-2 px-1 text-xs data-[state=active]:bg-[#A81818] data-[state=active]:text-white"
                    >
                      <role.icon className="h-4 w-4" />
                      <span className="hidden sm:inline">{role.label}</span>
                    </TabsTrigger>
                  ))}
                </TabsList>

                {ROLES.map((role) => (
                  <TabsContent key={role.id} value={role.id} className="mt-6">
                    <form onSubmit={handleLogin} className="space-y-4">
                      <div className="space-y-2">
                        <Label htmlFor="email">
                          {(activeRole === 'student' || activeRole === 'parent') ? 'Mobile Number' : 'Email'}
                        </Label>
                        <Input
                          id="email"
                          type={(activeRole === 'student' || activeRole === 'parent') ? 'text' : 'email'}
                          placeholder={(activeRole === 'student' || activeRole === 'parent') ? 'Enter registered mobile number' : `Enter your ${role.label.toLowerCase()} email`}
                          value={email}
                          onChange={(e) => setEmail(e.target.value)}
                          data-testid="login-email-input"
                          className="h-11"
                          required
                        />
                      </div>

                      <div className="space-y-2">
                        <Label htmlFor="password">Password</Label>
                        <div className="relative">
                          <Input
                            id="password"
                            type={showPassword ? 'text' : 'password'}
                            placeholder="Enter your password"
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            data-testid="login-password-input"
                            className="h-11 pr-10"
                            required
                          />
                          <button
                            type="button"
                            onClick={() => setShowPassword(!showPassword)}
                            className="absolute right-3 top-1/2 -translate-y-1/2 text-stone-400 hover:text-stone-600"
                          >
                            {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                          </button>
                        </div>
                      </div>

                      <Button
                        type="submit"
                        data-testid="login-submit-btn"
                        className="w-full h-11 bg-[#A81818] hover:bg-[#8B1414] text-white"
                        disabled={isLoading}
                      >
                        {isLoading ? (
                          <>
                            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                            Logging in...
                          </>
                        ) : (
                          `Login as ${role.label}`
                        )}
                      </Button>

                      <div className="flex items-center justify-end">
                        <a
                          href="/forgot-password"
                          className="text-sm text-[#A81818] hover:underline"
                          data-testid="forgot-password-link"
                        >
                          Forgot Password?
                        </a>
                      </div>
                    </form>
                  </TabsContent>
                ))}
              </Tabs>
            </CardContent>
          </Card>
          <div className="text-center mt-4">
            <button onClick={() => navigate('/')} className="text-sm text-stone-400 hover:text-[#A81818] hover:underline transition-colors" data-testid="back-to-home">
              ← Back to Institute Selection
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
