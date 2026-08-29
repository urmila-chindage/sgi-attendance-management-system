import React, { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { authAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Label } from '../components/ui/label';
import { Input } from '../components/ui/input';
import { 
  Mail, Lock, Loader2, ArrowLeft, CheckCircle2, Eye, EyeOff
} from 'lucide-react';

export default function ForgotPasswordPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const resetToken = searchParams.get('token');
  
  const [step, setStep] = useState(resetToken ? 'reset' : 'request');
  const [loading, setLoading] = useState(false);
  const [email, setEmail] = useState('');
  
  const [resetData, setResetData] = useState({
    token: resetToken || '',
    new_password: '',
    confirm_password: '',
  });
  
  const [showPassword, setShowPassword] = useState(false);

  const handleRequestReset = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const response = await authAPI.forgotPassword({ email });
      if (response.data.reset_token) {
        toast.success('Reset token generated! You can now set a new password.');
        setResetData({ ...resetData, token: response.data.reset_token });
        setStep('reset');
      } else {
        toast.error('No account found with this email. Please check and try again.');
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to process request');
    } finally {
      setLoading(false);
    }
  };

  const handleResetPassword = async (e) => {
    e.preventDefault();
    if (resetData.new_password !== resetData.confirm_password) {
      toast.error('Passwords do not match');
      return;
    }
    if (resetData.new_password.length < 6) {
      toast.error('Password must be at least 6 characters');
      return;
    }
    setLoading(true);
    try {
      await authAPI.resetPassword({
        token: resetData.token,
        new_password: resetData.new_password,
      });
      toast.success('Password reset successfully! You can now login.');
      navigate('/');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to reset password');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-stone-100 to-stone-200 p-4">
      <Card className="w-full max-w-md">
        <CardHeader className="text-center">
          <div className="flex justify-center mb-4">
            <div className="w-16 h-16 rounded-full bg-[#A81818] flex items-center justify-center">
              <Lock className="h-8 w-8 text-white" />
            </div>
          </div>
          <CardTitle className="font-heading text-2xl">
            {step === 'request' ? 'Forgot Password?' : 'Reset Password'}
          </CardTitle>
          <p className="text-stone-500 text-sm mt-2">
            {step === 'request' 
              ? 'Enter your registered email to reset your password'
              : 'Enter your new password below'
            }
          </p>
        </CardHeader>
        <CardContent>
          {step === 'request' ? (
            <form onSubmit={handleRequestReset} className="space-y-4">
              <div>
                <Label className="flex items-center gap-2">
                  <Mail className="h-4 w-4 text-stone-400" />
                  Email Address
                </Label>
                <Input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="Enter your registered email"
                  data-testid="forgot-email-input"
                  required
                />
              </div>
              
              <Button
                type="submit"
                className="w-full bg-[#A81818] hover:bg-[#8B1414]"
                disabled={loading}
                data-testid="send-reset-btn"
              >
                {loading ? (
                  <><Loader2 className="mr-2 h-4 w-4 animate-spin" />Processing...</>
                ) : (
                  'Reset Password'
                )}
              </Button>
              
              <div className="text-center">
                <Link to="/" className="text-sm text-[#A81818] hover:underline">
                  <ArrowLeft className="inline h-4 w-4 mr-1" />
                  Back to Login
                </Link>
              </div>
            </form>
          ) : (
            <form onSubmit={handleResetPassword} className="space-y-4">
              <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-lg text-center">
                <CheckCircle2 className="h-5 w-5 text-emerald-600 mx-auto mb-1" />
                <p className="text-sm text-emerald-700 font-medium">Identity verified! Set your new password.</p>
              </div>

              <div>
                <Label>New Password</Label>
                <div className="relative">
                  <Input
                    type={showPassword ? 'text' : 'password'}
                    value={resetData.new_password}
                    onChange={(e) => setResetData({ ...resetData, new_password: e.target.value })}
                    placeholder="Enter new password (min 6 characters)"
                    data-testid="reset-password-input"
                    required
                    minLength={6}
                  />
                  <button
                    type="button"
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-stone-400 hover:text-stone-600"
                    onClick={() => setShowPassword(!showPassword)}
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>
              
              <div>
                <Label>Confirm New Password</Label>
                <Input
                  type={showPassword ? 'text' : 'password'}
                  value={resetData.confirm_password}
                  onChange={(e) => setResetData({ ...resetData, confirm_password: e.target.value })}
                  placeholder="Confirm new password"
                  data-testid="reset-confirm-input"
                  required
                />
              </div>
              
              <Button
                type="submit"
                className="w-full bg-[#A81818] hover:bg-[#8B1414]"
                disabled={loading}
                data-testid="reset-password-btn"
              >
                {loading ? (
                  <><Loader2 className="mr-2 h-4 w-4 animate-spin" />Resetting...</>
                ) : (
                  'Set New Password'
                )}
              </Button>
              
              <div className="text-center">
                <button
                  type="button"
                  onClick={() => setStep('request')}
                  className="text-sm text-[#A81818] hover:underline"
                >
                  <ArrowLeft className="inline h-4 w-4 mr-1" />
                  Try Different Email
                </button>
              </div>
            </form>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
