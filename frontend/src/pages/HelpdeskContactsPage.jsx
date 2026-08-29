import React, { useState, useEffect } from 'react';
import { helpdeskAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { 
  Phone, Mail, Building2, Bus, Home, GraduationCap, Wallet, Save, Loader2
} from 'lucide-react';

const contactFields = [
  { key: 'account_office', label: 'Account Office', icon: Wallet, description: 'Fee payment, financial queries' },
  { key: 'admin_office', label: 'Admin Office', icon: Building2, description: 'General administration' },
  { key: 'scholarship', label: 'Scholarship Office', icon: GraduationCap, description: 'Scholarship applications & queries' },
  { key: 'transport', label: 'Transport Office', icon: Bus, description: 'Bus routes, transport facilities' },
  { key: 'hostel', label: 'Hostel Office', icon: Home, description: 'Hostel accommodation queries' },
];

export default function HelpdeskContactsPage() {
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [contacts, setContacts] = useState({
    account_office: { name: '', phone: '', email: '' },
    admin_office: { name: '', phone: '', email: '' },
    scholarship: { name: '', phone: '', email: '' },
    transport: { name: '', phone: '', email: '' },
    hostel: { name: '', phone: '', email: '' },
  });

  useEffect(() => {
    fetchContacts();
  }, []);

  const fetchContacts = async () => {
    try {
      const response = await helpdeskAPI.getContacts();
      if (response.data) {
        setContacts(prev => ({
          ...prev,
          ...response.data
        }));
      }
    } catch (error) {
      console.error('Failed to fetch contacts:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleChange = (key, field, value) => {
    setContacts(prev => ({
      ...prev,
      [key]: {
        ...prev[key],
        [field]: value
      }
    }));
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await helpdeskAPI.updateContacts(contacts);
      toast.success('Helpdesk contacts updated successfully');
    } catch (error) {
      toast.error('Failed to update contacts');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="h-8 w-8 animate-spin text-[#A81818]" />
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-fade-in" data-testid="helpdesk-contacts-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-heading text-2xl font-bold text-stone-800">Helpdesk Contacts</h1>
          <p className="text-stone-500">Manage contact information displayed to students and parents</p>
        </div>
        <Button
          onClick={handleSave}
          className="bg-[#A81818] hover:bg-[#8B1414]"
          disabled={saving}
          data-testid="save-contacts-btn"
        >
          {saving ? (
            <>
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              Saving...
            </>
          ) : (
            <>
              <Save className="mr-2 h-4 w-4" />
              Save Changes
            </>
          )}
        </Button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {contactFields.map(({ key, label, icon: Icon, description }) => (
          <Card key={key} className="border-l-4 border-l-[#A81818]">
            <CardHeader className="pb-3">
              <CardTitle className="flex items-center gap-2 text-base">
                <Icon className="h-5 w-5 text-[#A81818]" />
                {label}
              </CardTitle>
              <CardDescription className="text-xs">{description}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <Label className="text-xs">Contact Person Name</Label>
                <Input
                  value={contacts[key]?.name || ''}
                  onChange={(e) => handleChange(key, 'name', e.target.value)}
                  placeholder="e.g., Mr. John Doe"
                  data-testid={`${key}-name`}
                />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label className="text-xs flex items-center gap-1">
                    <Phone className="h-3 w-3" /> Phone
                  </Label>
                  <Input
                    value={contacts[key]?.phone || ''}
                    onChange={(e) => handleChange(key, 'phone', e.target.value)}
                    placeholder="e.g., 0230-2463800"
                    data-testid={`${key}-phone`}
                  />
                </div>
                <div>
                  <Label className="text-xs flex items-center gap-1">
                    <Mail className="h-3 w-3" /> Email
                  </Label>
                  <Input
                    type="email"
                    value={contacts[key]?.email || ''}
                    onChange={(e) => handleChange(key, 'email', e.target.value)}
                    placeholder="e.g., accounts@sgi.ac.in"
                    data-testid={`${key}-email`}
                  />
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Preview Section */}
      <Card className="bg-stone-50">
        <CardHeader>
          <CardTitle className="text-base">Preview (How students/parents will see this)</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {contactFields.map(({ key, label, icon: Icon }) => {
              const contact = contacts[key];
              if (!contact?.name && !contact?.phone && !contact?.email) return null;
              
              return (
                <div key={key} className="p-4 bg-white rounded-lg border">
                  <div className="flex items-center gap-2 mb-2">
                    <Icon className="h-4 w-4 text-[#A81818]" />
                    <span className="font-medium text-sm">{label}</span>
                  </div>
                  {contact?.name && <p className="text-sm font-medium text-stone-800">{contact.name}</p>}
                  {contact?.phone && (
                    <p className="text-sm text-stone-600 flex items-center gap-1">
                      <Phone className="h-3 w-3" /> {contact.phone}
                    </p>
                  )}
                  {contact?.email && (
                    <p className="text-sm text-stone-600 flex items-center gap-1">
                      <Mail className="h-3 w-3" /> {contact.email}
                    </p>
                  )}
                </div>
              );
            })}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
