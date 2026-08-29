import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { profileAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Loader2, User, Phone, MapPin, Mail } from 'lucide-react';

export default function ProfileCompletionPage() {
  const { user, updateUser } = useAuth();
  const [form, setForm] = useState({
    name: user?.name || '',
    contact1: '',
    contact2: '',
    address: '',
    email: '',
  });
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.name.trim() || !form.contact1.trim() || !form.address.trim()) {
      toast.error('Please fill Name, Mobile Number, and Address');
      return;
    }
    setSubmitting(true);
    try {
      await profileAPI.completeProfile(form);
      updateUser({ profile_completed: true, name: form.name, phone: form.contact1 });
      toast.success('Profile completed successfully!');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to save profile');
    } finally {
      setSubmitting(false);
    }
  };

  const update = (field, val) => setForm(prev => ({ ...prev, [field]: val }));

  return (
    <div className="min-h-screen bg-[#FAFAF8] flex items-center justify-center p-4" data-testid="profile-completion-page">
      <Card className="w-full max-w-lg shadow-xl border-t-4 border-t-[#A81818]">
        <CardHeader className="text-center pb-2">
          <div className="w-16 h-16 rounded-full bg-[#A81818]/10 flex items-center justify-center mx-auto mb-3">
            <User className="h-8 w-8 text-[#A81818]" />
          </div>
          <CardTitle className="text-xl font-heading text-stone-800">
            Complete Your Profile
          </CardTitle>
          <p className="text-sm text-stone-500 mt-1">
            Welcome! Please fill in your details to continue.
            <br />
            <span className="text-xs text-stone-400">PRN: {user?.enrollment_no}</span>
          </p>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <Label className="flex items-center gap-1.5">
                <User className="h-3.5 w-3.5" /> Full Name <span className="text-red-500">*</span>
              </Label>
              <Input
                value={form.name}
                onChange={(e) => update('name', e.target.value)}
                placeholder="Enter your full name"
                data-testid="profile-name"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <Label className="flex items-center gap-1.5">
                  <Phone className="h-3.5 w-3.5" /> Contact No. 1 <span className="text-red-500">*</span>
                </Label>
                <Input
                  value={form.contact1}
                  onChange={(e) => update('contact1', e.target.value)}
                  placeholder="Primary contact"
                  data-testid="profile-contact1"
                />
              </div>
              <div>
                <Label className="flex items-center gap-1.5">
                  <Phone className="h-3.5 w-3.5" /> Contact No. 2
                </Label>
                <Input
                  value={form.contact2}
                  onChange={(e) => update('contact2', e.target.value)}
                  placeholder="Optional"
                  data-testid="profile-contact2"
                />
              </div>
            </div>

            <div>
              <Label className="flex items-center gap-1.5">
                <MapPin className="h-3.5 w-3.5" /> Address <span className="text-red-500">*</span>
              </Label>
              <Input
                value={form.address}
                onChange={(e) => update('address', e.target.value)}
                placeholder="Enter your address"
                data-testid="profile-address"
              />
            </div>

            <div>
              <Label className="flex items-center gap-1.5">
                <Mail className="h-3.5 w-3.5" /> Email <span className="text-stone-400 text-xs">(optional)</span>
              </Label>
              <Input
                type="email"
                value={form.email}
                onChange={(e) => update('email', e.target.value)}
                placeholder="Enter your email"
                data-testid="profile-email"
              />
            </div>

            <Button
              type="submit"
              className="w-full bg-[#A81818] hover:bg-[#8B1414] mt-2"
              disabled={submitting}
              data-testid="profile-submit-btn"
            >
              {submitting ? (
                <><Loader2 className="h-4 w-4 mr-2 animate-spin" />Saving...</>
              ) : (
                'Complete Profile & Continue'
              )}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
