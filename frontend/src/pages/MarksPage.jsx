import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { testAPI, subjectAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Badge } from '../components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '../components/ui/dialog';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '../components/ui/table';
import { BRANCHES, YEARS, DIVISIONS } from '../lib/utils';
import { useDepartments } from '../hooks/useDepartments';
import { 
  FileText, 
  Loader2, 
  Save, 
  Plus, 
  Trash2, 
  Download, 
  FileSpreadsheet,
  ClipboardList,
  Eye,
  Printer,
  CheckCircle,
  Lock
} from 'lucide-react';

export default function MarksPage() {
  const { user } = useAuth();
  const [loading, setLoading] = useState(true);
  const [tests, setTests] = useState([]);
  const [subjects, setSubjects] = useState([]);
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [activeTab, setActiveTab] = useState('tests');
  
  // Test detail view
  const [selectedTest, setSelectedTest] = useState(null);
  const [testDetails, setTestDetails] = useState(null);
  const [testMarks, setTestMarks] = useState({});
  const [loadingDetails, setLoadingDetails] = useState(false);
  const [savingMarks, setSavingMarks] = useState(false);
  const [downloading, setDownloading] = useState(false);

  // Create test form
  const [formData, setFormData] = useState({
    test_name: '',
    date: new Date().toISOString().split('T')[0],
    min_marks: 0,
    max_marks: 20,
    branch: user?.department || '',
    year: '',
    division: '',
    subject_id: '',
  });

  const { departments: dynamicBranches } = useDepartments();

  const availableBranches = user?.role === 'hod' 
    ? dynamicBranches.filter(b => b.value === user.department)
    : dynamicBranches;

  useEffect(() => {
    fetchTests();
  }, []);

  useEffect(() => {
    if (formData.branch && formData.year) {
      fetchSubjects();
    }
  }, [formData.branch, formData.year]);

  const fetchTests = async () => {
    setLoading(true);
    try {
      const response = await testAPI.getTests();
      setTests(response.data);
    } catch (error) {
      toast.error('Failed to fetch tests');
    } finally {
      setLoading(false);
    }
  };

  const fetchSubjects = async () => {
    try {
      const response = await subjectAPI.getSubjects({
        branch: formData.branch,
        year: parseInt(formData.year),
      });
      setSubjects(response.data);
    } catch (error) {
      console.error('Failed to fetch subjects:', error);
    }
  };

  const resetForm = () => {
    setFormData({
      test_name: '',
      date: new Date().toISOString().split('T')[0],
      min_marks: 0,
      max_marks: 20,
      branch: user?.department || '',
      year: '',
      division: '',
      subject_id: '',
    });
  };

  const handleCreateTest = async (e) => {
    e.preventDefault();
    
    if (!formData.test_name || !formData.branch || !formData.year || !formData.division) {
      toast.error('Please fill all required fields');
      return;
    }

    setIsSubmitting(true);
    try {
      await testAPI.createTest({
        test_name: formData.test_name,
        date: formData.date,
        min_marks: parseFloat(formData.min_marks) || 0,
        max_marks: parseFloat(formData.max_marks),
        branch: formData.branch,
        year: parseInt(formData.year),
        division: formData.division,
        subject_id: formData.subject_id || null,
      });
      toast.success('Test created successfully');
      setIsDialogOpen(false);
      resetForm();
      fetchTests();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create test');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleViewTest = async (test) => {
    setSelectedTest(test);
    setLoadingDetails(true);
    setActiveTab('entry');
    
    try {
      const response = await testAPI.getTest(test.id);
      setTestDetails(response.data);
      
      // Initialize marks state
      const marksState = {};
      response.data.students.forEach((student) => {
        marksState[student.student_id] = student.obtained_marks ?? '';
      });
      setTestMarks(marksState);
    } catch (error) {
      toast.error('Failed to load test details');
    } finally {
      setLoadingDetails(false);
    }
  };

  const handleSaveMarks = async () => {
    if (!selectedTest) return;

    setSavingMarks(true);
    try {
      const marksData = Object.entries(testMarks)
        .filter(([_, marks]) => marks !== '' && marks !== null)
        .map(([student_id, obtained_marks]) => ({
          student_id,
          obtained_marks: parseFloat(obtained_marks),
        }));

      await testAPI.saveMarks(selectedTest.id, { test_id: selectedTest.id, marks: marksData });
      toast.success('Marks saved successfully');
      
      // Refresh test details
      const response = await testAPI.getTest(selectedTest.id);
      setTestDetails(response.data);
    } catch (error) {
      toast.error('Failed to save marks');
    } finally {
      setSavingMarks(false);
    }
  };

  const handleFinalizeTest = async () => {
    if (!selectedTest) return;
    
    if (!window.confirm('Finalizing will lock the marks. Are you sure?')) return;

    try {
      await testAPI.finalizeTest(selectedTest.id);
      toast.success('Test finalized');
      fetchTests();
      
      // Refresh test details
      const response = await testAPI.getTest(selectedTest.id);
      setTestDetails(response.data);
      setSelectedTest(response.data.test);
    } catch (error) {
      toast.error('Failed to finalize test');
    }
  };

  const handleDeleteTest = async (testId) => {
    if (!window.confirm('Are you sure you want to delete this test?')) return;

    try {
      await testAPI.deleteTest(testId);
      toast.success('Test deleted');
      fetchTests();
      if (selectedTest?.id === testId) {
        setSelectedTest(null);
        setTestDetails(null);
        setActiveTab('tests');
      }
    } catch (error) {
      toast.error('Failed to delete test');
    }
  };

  const handleDownloadPDF = async () => {
    if (!selectedTest) return;
    setDownloading(true);
    try {
      const blob = await testAPI.getReportPDF(selectedTest.id);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `test_report_${selectedTest.test_name}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
      toast.success('PDF downloaded');
    } catch (error) {
      toast.error('Failed to download PDF');
    } finally {
      setDownloading(false);
    }
  };

  const handleDownloadWord = async () => {
    if (!selectedTest) return;
    setDownloading(true);
    try {
      const blob = await testAPI.getReportWord(selectedTest.id);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `test_report_${selectedTest.test_name}.docx`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
      toast.success('Word document downloaded');
    } catch (error) {
      toast.error('Failed to download Word document');
    } finally {
      setDownloading(false);
    }
  };

  const handlePrint = () => {
    window.print();
  };

  const updateMarks = (studentId, value) => {
    const maxMarks = selectedTest?.max_marks || 100;
    const minMarks = selectedTest?.min_marks || 0;
    const numValue = value === '' ? '' : Math.min(maxMarks, Math.max(minMarks, parseFloat(value) || 0));
    setTestMarks((prev) => ({
      ...prev,
      [studentId]: numValue,
    }));
  };

  // Calculate statistics for current test
  const calculateStats = () => {
    if (!testDetails?.students) return null;
    
    const withMarks = testDetails.students.filter(s => s.obtained_marks !== null);
    const total = testDetails.students.length;
    const appeared = withMarks.length;
    
    if (appeared === 0) return { total, appeared: 0, minScore: 0, maxScore: 0, passed: 0, failed: 0, above60: 0, passPercent: 0 };
    
    const marks = withMarks.map(s => s.obtained_marks);
    const minScore = Math.min(...marks);
    const maxScore = Math.max(...marks);
    const passingMarks = testDetails.test.max_marks * 0.4;
    const passed = marks.filter(m => m >= passingMarks).length;
    const failed = appeared - passed;
    const above60 = marks.filter(m => m >= testDetails.test.max_marks * 0.6).length;
    const passPercent = ((passed / appeared) * 100).toFixed(2);
    
    return { total, appeared, minScore, maxScore, passed, failed, above60, passPercent };
  };

  return (
    <div className="space-y-6 animate-fade-in" data-testid="marks-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-heading text-2xl font-bold text-stone-800">Test & Marks Management</h1>
          <p className="text-stone-500">Create tests, enter marks, and generate reports</p>
        </div>

        <Dialog open={isDialogOpen} onOpenChange={(open) => { setIsDialogOpen(open); if (!open) resetForm(); }}>
          <DialogTrigger asChild>
            <Button className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="create-test-btn">
              <Plus className="h-4 w-4 mr-2" />
              Create Test
            </Button>
          </DialogTrigger>
          <DialogContent className="max-w-lg">
            <DialogHeader>
              <DialogTitle className="font-heading">Create New Test</DialogTitle>
            </DialogHeader>
            <form onSubmit={handleCreateTest} className="space-y-4">
              <div>
                <Label>Test Name *</Label>
                <Input
                  value={formData.test_name}
                  onChange={(e) => setFormData({ ...formData, test_name: e.target.value })}
                  placeholder="e.g., Unit Test 1, Mid Sem, Class Test"
                  data-testid="test-name-input"
                  required
                />
              </div>
              
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label>Date of Test *</Label>
                  <Input
                    type="date"
                    value={formData.date}
                    onChange={(e) => setFormData({ ...formData, date: e.target.value })}
                    data-testid="test-date-input"
                    required
                  />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <Label>Min Marks</Label>
                    <Input
                      type="number"
                      min="0"
                      value={formData.min_marks}
                      onChange={(e) => setFormData({ ...formData, min_marks: e.target.value })}
                      data-testid="min-marks-input"
                    />
                  </div>
                  <div>
                    <Label>Max Marks *</Label>
                    <Input
                      type="number"
                      min="1"
                      value={formData.max_marks}
                      onChange={(e) => setFormData({ ...formData, max_marks: e.target.value })}
                      data-testid="max-marks-input"
                      required
                    />
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <Label>Branch *</Label>
                  <Select value={formData.branch} onValueChange={(v) => setFormData({ ...formData, branch: v })}>
                    <SelectTrigger data-testid="test-branch-select"><SelectValue placeholder="Select" /></SelectTrigger>
                    <SelectContent>
                      {availableBranches.map((b) => (
                        <SelectItem key={b.value} value={b.value}>{b.value}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <Label>Year *</Label>
                  <Select value={formData.year} onValueChange={(v) => setFormData({ ...formData, year: v })}>
                    <SelectTrigger data-testid="test-year-select"><SelectValue placeholder="Select" /></SelectTrigger>
                    <SelectContent>
                      {YEARS.map((y) => (
                        <SelectItem key={y.value} value={y.value.toString()}>{y.label}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <Label>Division *</Label>
                  <Select value={formData.division} onValueChange={(v) => setFormData({ ...formData, division: v })}>
                    <SelectTrigger data-testid="test-division-select"><SelectValue placeholder="Select" /></SelectTrigger>
                    <SelectContent>
                      {DIVISIONS.map((d) => (
                        <SelectItem key={d} value={d}>Div {d}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>

              <div>
                <Label>Subject (Optional)</Label>
                <Select value={formData.subject_id || "none"} onValueChange={(v) => setFormData({ ...formData, subject_id: v === "none" ? "" : v })}>
                  <SelectTrigger data-testid="test-subject-select"><SelectValue placeholder="Select subject" /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="none">No specific subject</SelectItem>
                    {subjects.map((s) => (
                      <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <Button
                type="submit"
                className="w-full bg-[#A81818] hover:bg-[#8B1414]"
                disabled={isSubmitting}
                data-testid="submit-test-btn"
              >
                {isSubmitting ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Creating...
                  </>
                ) : (
                  'Create Test'
                )}
              </Button>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList>
          <TabsTrigger value="tests" className="flex items-center gap-2">
            <ClipboardList className="h-4 w-4" />
            All Tests
          </TabsTrigger>
          {selectedTest && (
            <TabsTrigger value="entry" className="flex items-center gap-2">
              <FileText className="h-4 w-4" />
              {selectedTest.test_name}
            </TabsTrigger>
          )}
        </TabsList>

        {/* Tests List Tab */}
        <TabsContent value="tests" className="mt-4">
          {loading ? (
            <div className="flex items-center justify-center py-12">
              <div className="spinner"></div>
            </div>
          ) : tests.length > 0 ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {tests.map((test) => (
                <Card key={test.id} className={`cursor-pointer transition-shadow hover:shadow-lg ${test.is_finalized ? 'border-emerald-200' : 'border-stone-200'}`}>
                  <CardHeader className="pb-2">
                    <div className="flex items-start justify-between">
                      <CardTitle className="text-base font-semibold">{test.test_name}</CardTitle>
                      <div className="flex items-center gap-1">
                        {test.is_finalized && (
                          <Badge className="bg-emerald-500 text-xs">
                            <Lock className="h-3 w-3 mr-1" />Finalized
                          </Badge>
                        )}
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={(e) => { e.stopPropagation(); handleDeleteTest(test.id); }}
                          className="text-red-500 hover:text-red-600 h-8 w-8 p-0"
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </div>
                  </CardHeader>
                  <CardContent onClick={() => handleViewTest(test)}>
                    <div className="space-y-2 text-sm">
                      <p className="text-stone-600">
                        <span className="font-medium">Date:</span> {test.date}
                      </p>
                      <p className="text-stone-600">
                        <span className="font-medium">Class:</span> {test.branch} Y{test.year} Div {test.division}
                      </p>
                      <p className="text-stone-600">
                        <span className="font-medium">Max Marks:</span> {test.max_marks}
                      </p>
                      {test.subject_name && (
                        <Badge variant="outline" className="text-xs">{test.subject_name}</Badge>
                      )}
                    </div>
                    <Button variant="outline" size="sm" className="mt-3 w-full" data-testid={`view-test-${test.id}`}>
                      <Eye className="h-4 w-4 mr-2" />
                      View & Enter Marks
                    </Button>
                  </CardContent>
                </Card>
              ))}
            </div>
          ) : (
            <Card>
              <CardContent className="py-12">
                <div className="text-center text-stone-500">
                  <ClipboardList className="h-12 w-12 mx-auto mb-3 opacity-50" />
                  <p>No tests created yet</p>
                  <p className="text-sm mt-1">Create a test to start entering marks</p>
                </div>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* Marks Entry Tab */}
        {selectedTest && (
          <TabsContent value="entry" className="mt-4 space-y-4">
            {loadingDetails ? (
              <div className="flex items-center justify-center py-12">
                <div className="spinner"></div>
              </div>
            ) : testDetails ? (
              <>
                {/* Test Info Header */}
                <Card className="border-l-4 border-l-[#A81818]">
                  <CardContent className="p-4">
                    <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
                      <div>
                        <h2 className="text-lg font-semibold text-stone-800">{testDetails.test.test_name}</h2>
                        <p className="text-sm text-stone-500">
                          {testDetails.test.branch} | Year {testDetails.test.year} | Division {testDetails.test.division}
                        </p>
                        <p className="text-sm text-stone-500">
                          Date: {testDetails.test.date} | Max Marks: {testDetails.test.max_marks}
                        </p>
                      </div>
                      <div className="flex flex-wrap gap-2">
                        <Button
                          onClick={handleSaveMarks}
                          disabled={savingMarks || testDetails.test.is_finalized}
                          className="bg-[#A81818] hover:bg-[#8B1414]"
                          data-testid="save-marks-btn"
                        >
                          {savingMarks ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : <Save className="h-4 w-4 mr-2" />}
                          Save Marks
                        </Button>
                        {!testDetails.test.is_finalized && (
                          <Button variant="outline" onClick={handleFinalizeTest}>
                            <CheckCircle className="h-4 w-4 mr-2" />
                            Finalize
                          </Button>
                        )}
                        <Button variant="outline" onClick={handleDownloadPDF} disabled={downloading}>
                          <Download className="h-4 w-4 mr-2" />
                          PDF
                        </Button>
                        <Button variant="outline" onClick={handleDownloadWord} disabled={downloading}>
                          <FileSpreadsheet className="h-4 w-4 mr-2" />
                          Word
                        </Button>
                        <Button variant="outline" onClick={handlePrint}>
                          <Printer className="h-4 w-4 mr-2" />
                          Print
                        </Button>
                      </div>
                    </div>
                  </CardContent>
                </Card>

                {/* Marks Entry Table */}
                <Card id="print-section">
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <FileText className="h-5 w-5 text-[#A81818]" />
                      Students ({testDetails.students.length})
                      {testDetails.test.is_finalized && (
                        <Badge className="bg-emerald-500 ml-2">
                          <Lock className="h-3 w-3 mr-1" />Locked
                        </Badge>
                      )}
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="overflow-x-auto">
                      <Table>
                        <TableHeader>
                          <TableRow>
                            <TableHead className="w-12">#</TableHead>
                            <TableHead className="w-32">Roll No.</TableHead>
                            <TableHead>Student Name</TableHead>
                            <TableHead className="w-40 text-center">
                              Marks (0-{testDetails.test.max_marks})
                            </TableHead>
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {testDetails.students.slice().sort((a, b) => {
                            const ra = parseInt(a.roll_number) || 0;
                            const rb = parseInt(b.roll_number) || 0;
                            return ra - rb;
                          }).map((student, index) => (
                            <TableRow key={student.student_id}>
                              <TableCell className="text-stone-500">{index + 1}</TableCell>
                              <TableCell className="font-medium">
                                {student.roll_number || student.enrollment_no}
                              </TableCell>
                              <TableCell>{student.student_name}</TableCell>
                              <TableCell>
                                <Input
                                  type="number"
                                  min={testDetails.test.min_marks}
                                  max={testDetails.test.max_marks}
                                  step="0.5"
                                  value={testMarks[student.student_id] ?? ''}
                                  onChange={(e) => updateMarks(student.student_id, e.target.value)}
                                  className="w-24 text-center mx-auto"
                                  placeholder="--"
                                  disabled={testDetails.test.is_finalized}
                                  data-testid={`marks-${student.student_id}`}
                                />
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </div>
                  </CardContent>
                </Card>

                {/* Result Analysis */}
                {calculateStats() && (
                  <Card>
                    <CardHeader>
                      <CardTitle className="text-base">Result Analysis</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                        {(() => {
                          const stats = calculateStats();
                          return (
                            <>
                              <div className="p-3 bg-stone-50 rounded-lg text-center">
                                <p className="text-xs text-stone-500">Students Appeared</p>
                                <p className="text-xl font-bold text-stone-800">{stats.appeared} / {stats.total}</p>
                              </div>
                              <div className="p-3 bg-blue-50 rounded-lg text-center">
                                <p className="text-xs text-stone-500">Min / Max Scored</p>
                                <p className="text-xl font-bold text-blue-600">{stats.minScore} / {stats.maxScore}</p>
                              </div>
                              <div className="p-3 bg-emerald-50 rounded-lg text-center">
                                <p className="text-xs text-stone-500">Passed / Failed</p>
                                <p className="text-xl font-bold">
                                  <span className="text-emerald-600">{stats.passed}</span>
                                  {' / '}
                                  <span className="text-red-600">{stats.failed}</span>
                                </p>
                              </div>
                              <div className="p-3 bg-amber-50 rounded-lg text-center">
                                <p className="text-xs text-stone-500">Pass Percentage</p>
                                <p className="text-xl font-bold text-amber-600">{stats.passPercent}%</p>
                              </div>
                              <div className="p-3 bg-purple-50 rounded-lg text-center col-span-2 md:col-span-4">
                                <p className="text-xs text-stone-500">Students Scored Above 60%</p>
                                <p className="text-xl font-bold text-purple-600">{stats.above60}</p>
                              </div>
                            </>
                          );
                        })()}
                      </div>
                    </CardContent>
                  </Card>
                )}
              </>
            ) : null}
          </TabsContent>
        )}
      </Tabs>

      {/* Print Styles */}
      <style>{`
        @media print {
          body * { visibility: hidden; }
          #print-section, #print-section * { visibility: visible; }
          #print-section { position: absolute; left: 0; top: 0; width: 100%; }
        }
      `}</style>
    </div>
  );
}
