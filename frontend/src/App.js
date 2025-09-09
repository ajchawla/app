import React, { useState, useEffect } from "react";
import "./App.css";
import { BrowserRouter, Routes, Route, Link } from "react-router-dom";
import axios from "axios";
import { Button } from "./components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "./components/ui/card";
import { Input } from "./components/ui/input";
import { Label } from "./components/ui/label";
import { Badge } from "./components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "./components/ui/tabs";
import { PlusCircle, DollarSign, Calendar, TrendingUp } from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Dashboard Component
const Dashboard = () => {
  const [summary, setSummary] = useState({});
  const [loans, setLoans] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    try {
      const [summaryRes, loansRes] = await Promise.all([
        axios.get(`${API}/dashboard/summary`),
        axios.get(`${API}/loans`)
      ]);
      setSummary(summaryRes.data);
      setLoans(loansRes.data);
    } catch (error) {
      console.error('Error fetching dashboard data:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100 flex items-center justify-center">
        <div className="text-slate-600">Loading...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100">
      <div className="container mx-auto px-6 py-8">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-4xl font-bold text-slate-800 mb-2">Loan Interest Calculator</h1>
          <p className="text-slate-600">Manage loans, tranches, and calculate daily interest with ACT/365 precision</p>
        </div>

        {/* Summary Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <Card className="bg-white shadow-sm border-0 hover:shadow-md transition-shadow">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-600 mb-1">Total Loans</p>
                  <p className="text-2xl font-bold text-slate-800">{summary.total_loans || 0}</p>
                </div>
                <DollarSign className="h-8 w-8 text-emerald-600" />
              </div>
            </CardContent>
          </Card>

          <Card className="bg-white shadow-sm border-0 hover:shadow-md transition-shadow">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-600 mb-1">Active Loans</p>
                  <p className="text-2xl font-bold text-slate-800">{summary.active_loans || 0}</p>
                </div>
                <TrendingUp className="h-8 w-8 text-blue-600" />
              </div>
            </CardContent>
          </Card>

          <Card className="bg-white shadow-sm border-0 hover:shadow-md transition-shadow">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-600 mb-1">Total Tranches</p>
                  <p className="text-2xl font-bold text-slate-800">{summary.total_tranches || 0}</p>
                </div>
                <Calendar className="h-8 w-8 text-purple-600" />
              </div>
            </CardContent>
          </Card>

          <Card className="bg-white shadow-sm border-0 hover:shadow-md transition-shadow">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-600 mb-1">Portfolio Value</p>
                  <p className="text-2xl font-bold text-slate-800">
                    ${(summary.total_portfolio_value || 0).toLocaleString()}
                  </p>
                </div>
                <DollarSign className="h-8 w-8 text-amber-600" />
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Recent Loans */}
        <Card className="bg-white shadow-sm border-0">
          <CardHeader className="border-b border-slate-100">
            <div className="flex items-center justify-between">
              <CardTitle className="text-xl text-slate-800">Recent Loans</CardTitle>
              <Link to="/loans">
                <Button variant="outline" size="sm">
                  <PlusCircle className="h-4 w-4 mr-2" />
                  Manage Loans
                </Button>
              </Link>
            </div>
          </CardHeader>
          <CardContent className="p-6">
            {loans.length === 0 ? (
              <div className="text-center py-8">
                <p className="text-slate-600 mb-4">No loans found</p>
                <Link to="/loans">
                  <Button>
                    <PlusCircle className="h-4 w-4 mr-2" />
                    Create Your First Loan
                  </Button>
                </Link>
              </div>
            ) : (
              <div className="space-y-4">
                {loans.slice(0, 5).map((loan) => (
                  <div key={loan.id} className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                    <div>
                      <h3 className="font-semibold text-slate-800">{loan.borrower}</h3>
                      <p className="text-sm text-slate-600">Started: {loan.start_date}</p>
                    </div>
                    <div className="text-right">
                      <p className="font-semibold text-slate-800">${loan.amount.toLocaleString()}</p>
                      <Badge variant={loan.status === 'Active' ? 'default' : 'secondary'}>
                        {loan.status}
                      </Badge>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

// Loan Management Component
const LoanManagement = () => {
  const [loans, setLoans] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [formData, setFormData] = useState({
    borrower: '',
    start_date: '',
    amount: '',
    status: 'Active'
  });

  useEffect(() => {
    fetchLoans();
  }, []);

  const fetchLoans = async () => {
    try {
      const response = await axios.get(`${API}/loans`);
      setLoans(response.data);
    } catch (error) {
      console.error('Error fetching loans:', error);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      await axios.post(`${API}/loans`, {
        ...formData,
        amount: parseFloat(formData.amount)
      });
      setFormData({ borrower: '', start_date: '', amount: '', status: 'Active' });
      setShowForm(false);
      fetchLoans();
    } catch (error) {
      console.error('Error creating loan:', error);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100">
      <div className="container mx-auto px-6 py-8">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-3xl font-bold text-slate-800 mb-2">Loan Management</h1>
            <p className="text-slate-600">Create and manage loan portfolios</p>
          </div>
          <Button onClick={() => setShowForm(!showForm)}>
            <PlusCircle className="h-4 w-4 mr-2" />
            New Loan
          </Button>
        </div>

        {showForm && (
          <Card className="mb-8 bg-white shadow-sm border-0">
            <CardHeader>
              <CardTitle>Create New Loan</CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleSubmit} className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <Label htmlFor="borrower">Borrower Name</Label>
                    <Input
                      id="borrower"
                      value={formData.borrower}
                      onChange={(e) => setFormData({...formData, borrower: e.target.value})}
                      required
                    />
                  </div>
                  <div>
                    <Label htmlFor="start_date">Start Date</Label>
                    <Input
                      id="start_date"
                      type="date"
                      value={formData.start_date}
                      onChange={(e) => setFormData({...formData, start_date: e.target.value})}
                      required
                    />
                  </div>
                  <div>
                    <Label htmlFor="amount">Loan Amount ($)</Label>
                    <Input
                      id="amount"
                      type="number"
                      step="0.01"
                      value={formData.amount}
                      onChange={(e) => setFormData({...formData, amount: e.target.value})}
                      required
                    />
                  </div>
                  <div>
                    <Label htmlFor="status">Status</Label>
                    <select
                      id="status"
                      className="w-full px-3 py-2 border border-slate-300 rounded-md"
                      value={formData.status}
                      onChange={(e) => setFormData({...formData, status: e.target.value})}
                    >
                      <option value="Active">Active</option>
                      <option value="Closed">Closed</option>
                      <option value="Default">Default</option>
                    </select>
                  </div>
                </div>
                <div className="flex gap-4">
                  <Button type="submit">Create Loan</Button>
                  <Button type="button" variant="outline" onClick={() => setShowForm(false)}>
                    Cancel
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>
        )}

        <Card className="bg-white shadow-sm border-0">
          <CardHeader>
            <CardTitle>All Loans</CardTitle>
          </CardHeader>
          <CardContent>
            {loans.length === 0 ? (
              <div className="text-center py-8">
                <p className="text-slate-600">No loans found</p>
              </div>
            ) : (
              <div className="space-y-4">
                {loans.map((loan) => (
                  <div key={loan.id} className="p-4 border border-slate-200 rounded-lg hover:bg-slate-50 transition-colors">
                    <div className="flex items-center justify-between">
                      <div>
                        <h3 className="font-semibold text-slate-800 text-lg">{loan.borrower}</h3>
                        <p className="text-slate-600">ID: {loan.id}</p>
                        <p className="text-slate-600">Started: {loan.start_date}</p>
                      </div>
                      <div className="text-right">
                        <p className="text-2xl font-bold text-slate-800">${loan.amount.toLocaleString()}</p>
                        <Badge variant={loan.status === 'Active' ? 'default' : 'secondary'}>
                          {loan.status}
                        </Badge>
                        <div className="mt-2">
                          <Link to={`/tranches?loan_id=${loan.id}`}>
                            <Button variant="outline" size="sm">
                              View Tranches
                            </Button>
                          </Link>
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

// Tranche Management Component  
const TrancheManagement = () => {
  const [tranches, setTranches] = useState([]);
  const [loans, setLoans] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [formData, setFormData] = useState({
    loan_id: '',
    disbursement_date: '',
    amount: '',
    status: 'Active'
  });

  // Get loan_id from URL params if available
  const urlParams = new URLSearchParams(window.location.search);
  const loanIdFromUrl = urlParams.get('loan_id');

  useEffect(() => {
    fetchTranches();
    fetchLoans();
  }, []);

  const fetchTranches = async () => {
    try {
      const url = loanIdFromUrl ? `${API}/tranches?loan_id=${loanIdFromUrl}` : `${API}/tranches`;
      const response = await axios.get(url);
      setTranches(response.data);
    } catch (error) {
      console.error('Error fetching tranches:', error);
    }
  };

  const fetchLoans = async () => {
    try {
      const response = await axios.get(`${API}/loans`);
      setLoans(response.data);
      // Pre-select loan if coming from loan page
      if (loanIdFromUrl && response.data.length > 0) {
        setFormData(prev => ({ ...prev, loan_id: loanIdFromUrl }));
      }
    } catch (error) {
      console.error('Error fetching loans:', error);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      await axios.post(`${API}/tranches`, {
        ...formData,
        amount: parseFloat(formData.amount)
      });
      setFormData({ loan_id: loanIdFromUrl || '', disbursement_date: '', amount: '', status: 'Active' });
      setShowForm(false);
      fetchTranches();
    } catch (error) {
      console.error('Error creating tranche:', error);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100">
      <div className="container mx-auto px-6 py-8">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-3xl font-bold text-slate-800 mb-2">Tranche Management</h1>
            <p className="text-slate-600">Manage loan tranches and interest calculations</p>
          </div>
          <Button onClick={() => setShowForm(!showForm)}>
            <PlusCircle className="h-4 w-4 mr-2" />
            New Tranche
          </Button>
        </div>

        {showForm && (
          <Card className="mb-8 bg-white shadow-sm border-0">
            <CardHeader>
              <CardTitle>Create New Tranche</CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleSubmit} className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <Label htmlFor="loan_id">Select Loan</Label>
                    <select
                      id="loan_id"
                      className="w-full px-3 py-2 border border-slate-300 rounded-md"
                      value={formData.loan_id}
                      onChange={(e) => setFormData({...formData, loan_id: e.target.value})}
                      required
                    >
                      <option value="">Select a loan...</option>
                      {loans.map((loan) => (
                        <option key={loan.id} value={loan.id}>
                          {loan.borrower} - ${loan.amount.toLocaleString()}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <Label htmlFor="disbursement_date">Disbursement Date</Label>
                    <Input
                      id="disbursement_date"
                      type="date"
                      value={formData.disbursement_date}
                      onChange={(e) => setFormData({...formData, disbursement_date: e.target.value})}
                      required
                    />
                  </div>
                  <div>
                    <Label htmlFor="amount">Tranche Amount ($)</Label>
                    <Input
                      id="amount"
                      type="number"
                      step="0.01"
                      value={formData.amount}
                      onChange={(e) => setFormData({...formData, amount: e.target.value})}
                      required
                    />
                  </div>
                  <div>
                    <Label htmlFor="status">Status</Label>
                    <select
                      id="status"
                      className="w-full px-3 py-2 border border-slate-300 rounded-md"
                      value={formData.status}
                      onChange={(e) => setFormData({...formData, status: e.target.value})}
                    >
                      <option value="Active">Active</option>
                      <option value="Closed">Closed</option>
                    </select>
                  </div>
                </div>
                <div className="flex gap-4">
                  <Button type="submit">Create Tranche</Button>
                  <Button type="button" variant="outline" onClick={() => setShowForm(false)}>
                    Cancel
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>
        )}

        <Card className="bg-white shadow-sm border-0">
          <CardHeader>
            <CardTitle>All Tranches</CardTitle>
          </CardHeader>
          <CardContent>
            {tranches.length === 0 ? (
              <div className="text-center py-8">
                <p className="text-slate-600">No tranches found</p>
              </div>
            ) : (
              <div className="space-y-4">
                {tranches.map((tranche) => {
                  const loan = loans.find(l => l.id === tranche.loan_id);
                  return (
                    <div key={tranche.id} className="p-4 border border-slate-200 rounded-lg hover:bg-slate-50 transition-colors">
                      <div className="flex items-center justify-between">
                        <div>
                          <h3 className="font-semibold text-slate-800 text-lg">
                            {loan ? loan.borrower : 'Unknown Borrower'}
                          </h3>
                          <p className="text-slate-600">Tranche ID: {tranche.id}</p>
                          <p className="text-slate-600">Disbursed: {tranche.disbursement_date}</p>
                        </div>
                        <div className="text-right">
                          <p className="text-2xl font-bold text-slate-800">${tranche.amount.toLocaleString()}</p>
                          <Badge variant={tranche.status === 'Active' ? 'default' : 'secondary'}>
                            {tranche.status}
                          </Badge>
                          <div className="mt-2 space-x-2">
                            <Link to={`/interest-rates?tranche_id=${tranche.id}`}>
                              <Button variant="outline" size="sm">
                                Interest Rates
                              </Button>
                            </Link>
                            <Link to={`/calculations?tranche_id=${tranche.id}`}>
                              <Button variant="outline" size="sm">
                                Calculations
                              </Button>
                            </Link>
                          </div>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

// Main App Component
function App() {
  return (
    <div className="App">
      <BrowserRouter>
        {/* Navigation */}
        <nav className="bg-white shadow-sm border-b border-slate-200">
          <div className="container mx-auto px-6">
            <div className="flex items-center justify-between h-16">
              <Link to="/" className="font-bold text-xl text-slate-800">
                Loan Calculator
              </Link>
              <div className="flex space-x-6">
                <Link to="/" className="text-slate-600 hover:text-slate-800 transition-colors">
                  Dashboard
                </Link>
                <Link to="/loans" className="text-slate-600 hover:text-slate-800 transition-colors">
                  Loans
                </Link>
                <Link to="/tranches" className="text-slate-600 hover:text-slate-800 transition-colors">
                  Tranches
                </Link>
              </div>
            </div>
          </div>
        </nav>

        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/loans" element={<LoanManagement />} />
          <Route path="/tranches" element={<TrancheManagement />} />
        </Routes>
      </BrowserRouter>
    </div>
  );
}

export default App;