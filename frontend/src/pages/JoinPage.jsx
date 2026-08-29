import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { inviteAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Loader2, CheckCircle, XCircle } from 'lucide-react';

export default function JoinPage() {
  const { inviteCode } = useParams();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [inviteData, setInviteData] = useState(null);
  const [error, setError] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const [formData, setFormData] = useState({
    name: '',
    password: '',
    confirmPassword: '',
    phone: '',
    enrollment_no: '',
    parent_email: '',
  });

  useEffect(() => {
    validateInvite();
  }, [inviteCode]);

  const validateInvite = async () => {
    try {
      const response = await inviteAPI.validateInvite(inviteCode);
      setInviteData(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Invalid or expired invite link');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (formData.password !== formData.confirmPassword) {
      toast.error('Passwords do not match');
      return;
    }

    if (formData.password.length < 6) {
      toast.error('Password must be at least 6 characters');
      return;
    }

    setIsSubmitting(true);

    try {
      await inviteAPI.registerViaInvite({
        invite_code: inviteCode,
        name: formData.name,
        password: formData.password,
        phone: formData.phone || null,
        enrollment_no: inviteData.role === 'student' ? formData.enrollment_no : null,
        parent_email: inviteData.role === 'student' ? formData.parent_email : null,
      });

      toast.success('Account created successfully! Please login.');
      navigate('/');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to create account');
    } finally {
      setIsSubmitting(false);
    }
  };

  const getRoleLabel = (role) => {
    const labels = {
      hod: 'Head of Department',
      lecturer: 'Lecturer',
      student: 'Student',
      parent: 'Parent',
    };
    return labels[role] || role;
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-stone-50">
        <div className="spinner"></div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-stone-50 p-4">
        <Card className="w-full max-w-md">
          <CardContent className="pt-6">
            <div className="text-center">
              <div className="mx-auto w-16 h-16 rounded-full bg-red-100 flex items-center justify-center mb-4">
                <XCircle className="h-8 w-8 text-red-600" />
              </div>
              <h2 className="text-xl font-semibold text-stone-800 mb-2">Invalid Invite</h2>
              <p className="text-stone-500 mb-6">{error}</p>
              <Button onClick={() => navigate('/')} variant="outline">
                Go to Login
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-stone-50 p-4">
      <Card className="w-full max-w-md">
        <CardHeader className="text-center">
          <img
            src="https://www.sginstitute.in/static/media/SGI.e32ba625.jpg"
            alt="SGI Logo"
            className="h-16 w-auto mx-auto mb-4"
          />
          <CardTitle className="font-heading text-xl">Join SGI Attendance System</CardTitle>
          <CardDescription>
            You've been invited to join as <strong>{getRoleLabel(inviteData.role)}</strong>
            {inviteData.department && ` in ${inviteData.department} Department`}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="bg-emerald-50 border border-emerald-200 rounded-lg p-3 mb-6">
            <div className="flex items-center gap-2 text-emerald-700">
              <CheckCircle className="h-5 w-5" />
              <span className="font-medium">Valid Invite</span>
            </div>
            <p className="text-sm text-emerald-600 mt-1">
              Email: {inviteData.email}
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <Label>Full Name</Label>
              <Input
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                placeholder="Enter your full name"
                required
                data-testid="join-name-input"
              />
            </div>

            <div>
              <Label>Password</Label>
              <Input
                type="password"
                value={formData.password}
                onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                placeholder="Create a password"
                required
                data-testid="join-password-input"
              />
            </div>

            <div>
              <Label>Confirm Password</Label>
              <Input
                type="password"
                value={formData.confirmPassword}
                onChange={(e) => setFormData({ ...formData, confirmPassword: e.target.value })}
                placeholder="Confirm your password"
                required
                data-testid="join-confirm-password-input"
              />
            </div>

            <div>
              <Label>Phone (Optional)</Label>
              <Input
                value={formData.phone}
                onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                placeholder="Your phone number"
                data-testid="join-phone-input"
              />
            </div>

            {inviteData.role === 'student' && (
              <>
                <div>
                  <Label>Enrollment Number</Label>
                  <Input
                    value={formData.enrollment_no}
                    onChange={(e) => setFormData({ ...formData, enrollment_no: e.target.value })}
                    placeholder="Your enrollment number"
                    required
                    data-testid="join-enrollment-input"
                  />
                </div>
                <div>
                  <Label>Parent's Email (Optional)</Label>
                  <Input
                    type="email"
                    value={formData.parent_email}
                    onChange={(e) => setFormData({ ...formData, parent_email: e.target.value })}
                    placeholder="parent@example.com"
                    data-testid="join-parent-email-input"
                  />
                </div>
              </>
            )}

            <Button
              type="submit"
              className="w-full bg-[#A81818] hover:bg-[#8B1414]"
              disabled={isSubmitting}
              data-testid="join-submit-btn"
            >
              {isSubmitting ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Creating Account...
                </>
              ) : (
                'Create Account'
              )}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
