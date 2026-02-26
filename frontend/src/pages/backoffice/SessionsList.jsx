import React, { useState, useEffect } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { apiClient, useAuth } from '@/App';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { 
  LayoutDashboard, MapPin, Zap, Users, Settings, LogOut,
  Activity, Search, Calendar, Clock, Battery, DollarSign,
  Menu, X, RefreshCw, Download, Filter
, Server } from 'lucide-react';
import { toast } from 'sonner';

// Sidebar Component
const Sidebar = ({ isOpen, onClose }) => {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const menuItems = [
    { icon: LayoutDashboard, label: 'Dashboard', path: '/backoffice/dashboard' },
    { icon: MapPin, label: 'Stations', path: '/backoffice/stations' },
    { icon: Activity, label: 'Sessions', path: '/backoffice/sessions' },
    { icon: Calendar, label: 'Reservations', path: '/backoffice/reservations' },
    { icon: Server, label: 'OCPP / CitrineOS', path: '/backoffice/ocpp' },
    { icon: Users, label: 'Users', path: '/backoffice/users', adminOnly: true },
    { icon: Settings, label: 'Settings', path: '/backoffice/settings' },
  ];

  return (
    <>
      {isOpen && <div className="fixed inset-0 bg-black/50 z-40 lg:hidden" onClick={onClose} />}
      <aside className={`fixed top-0 left-0 h-full w-64 sidebar z-50 transform transition-transform duration-300 lg:translate-x-0 ${isOpen ? 'translate-x-0' : '-translate-x-full'}`}>
        <div className="flex flex-col h-full p-4">
          <div className="flex items-center gap-3 mb-8 px-2">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center">
              <Zap className="w-6 h-6 text-white" />
            </div>
            <span className="text-xl font-heading font-bold text-white">WATTSC</span>
            <button className="ml-auto lg:hidden text-slate-400" onClick={onClose}><X className="w-6 h-6" /></button>
          </div>
          <div className="flex items-center gap-3 mb-6 px-2 py-3 rounded-xl bg-white/5">
            <Avatar className="w-10 h-10">
              <AvatarImage src={user?.avatar_url} />
              <AvatarFallback className="bg-indigo-600 text-white">{user?.full_name?.charAt(0) || 'U'}</AvatarFallback>
            </Avatar>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-white truncate">{user?.full_name}</p>
              <p className="text-xs text-slate-400 capitalize">{user?.role}</p>
            </div>
          </div>
          <nav className="flex-1 space-y-1">
            {menuItems.map((item) => {
              if (item.adminOnly && user?.role !== 'admin') return null;
              const isActive = location.pathname === item.path;
              return (
                <Link key={item.path} to={item.path} className={`sidebar-item ${isActive ? 'active' : ''}`} onClick={onClose}>
                  <item.icon className="w-5 h-5" />{item.label}
                </Link>
              );
            })}
          </nav>
          <button className="sidebar-item text-red-400 hover:text-red-300 hover:bg-red-500/10" onClick={() => { logout(); navigate('/login'); }}>
            <LogOut className="w-5 h-5" />Sign Out
          </button>
        </div>
      </aside>
    </>
  );
};

const SessionsList = () => {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [stats, setStats] = useState({ total: 0, active: 0, completed: 0, revenue: 0, energy: 0 });

  useEffect(() => {
    fetchSessions();
  }, [statusFilter]);

  const fetchSessions = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      params.append('limit', '100');
      if (statusFilter !== 'all') {
        params.append('status', statusFilter);
      }
      
      const response = await apiClient.get(`/sessions?${params.toString()}`);
      setSessions(response.data);
      
      // Calculate stats
      const allSessions = response.data;
      setStats({
        total: allSessions.length,
        active: allSessions.filter(s => s.status === 'charging').length,
        completed: allSessions.filter(s => s.status === 'completed').length,
        revenue: allSessions.reduce((acc, s) => acc + (s.total_amount || 0), 0),
        energy: allSessions.reduce((acc, s) => acc + (s.energy_delivered_kwh || 0), 0)
      });
    } catch (error) {
      toast.error('Failed to load sessions');
    } finally {
      setLoading(false);
    }
  };

  const getStatusBadge = (status) => {
    const styles = {
      pending: 'bg-amber-100 text-amber-700',
      authorized: 'bg-blue-100 text-blue-700',
      charging: 'bg-emerald-100 text-emerald-700 animate-pulse',
      completed: 'bg-slate-100 text-slate-700',
      failed: 'bg-red-100 text-red-700',
      cancelled: 'bg-slate-100 text-slate-500'
    };
    return styles[status] || 'bg-slate-100 text-slate-700';
  };

  const formatDuration = (start, end) => {
    if (!start) return '-';
    const startDate = new Date(start);
    const endDate = end ? new Date(end) : new Date();
    const mins = Math.floor((endDate - startDate) / 60000);
    if (mins < 60) return `${mins}m`;
    const hours = Math.floor(mins / 60);
    return `${hours}h ${mins % 60}m`;
  };

  const filteredSessions = sessions.filter(s => {
    if (!searchQuery) return true;
    return s.station_id?.toLowerCase().includes(searchQuery.toLowerCase()) ||
           s.user_id?.toLowerCase().includes(searchQuery.toLowerCase());
  });

  return (
    <div className="min-h-screen bg-slate-50">
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      <div className="lg:ml-64">
        <header className="bg-white border-b border-slate-200 sticky top-0 z-30">
          <div className="flex items-center justify-between px-4 lg:px-8 h-16">
            <div className="flex items-center gap-4">
              <button className="lg:hidden p-2 hover:bg-slate-100 rounded-lg" onClick={() => setSidebarOpen(true)}>
                <Menu className="w-6 h-6" />
              </button>
              <h1 className="text-xl font-heading font-bold">Charging Sessions</h1>
            </div>
            <div className="flex items-center gap-2">
              <Button variant="outline" size="sm" onClick={fetchSessions}>
                <RefreshCw className="w-4 h-4 mr-2" />Refresh
              </Button>
              <Button variant="outline" size="sm">
                <Download className="w-4 h-4 mr-2" />Export
              </Button>
            </div>
          </div>
        </header>

        <main className="p-4 lg:p-8">
          {/* Stats Cards */}
          <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-6">
            <Card>
              <CardContent className="p-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-indigo-100 flex items-center justify-center">
                    <Activity className="w-5 h-5 text-indigo-600" />
                  </div>
                  <div>
                    <p className="text-2xl font-bold">{stats.total}</p>
                    <p className="text-xs text-slate-500">Total Sessions</p>
                  </div>
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-emerald-100 flex items-center justify-center">
                    <Zap className="w-5 h-5 text-emerald-600" />
                  </div>
                  <div>
                    <p className="text-2xl font-bold">{stats.active}</p>
                    <p className="text-xs text-slate-500">Active Now</p>
                  </div>
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-blue-100 flex items-center justify-center">
                    <Clock className="w-5 h-5 text-blue-600" />
                  </div>
                  <div>
                    <p className="text-2xl font-bold">{stats.completed}</p>
                    <p className="text-xs text-slate-500">Completed</p>
                  </div>
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-amber-100 flex items-center justify-center">
                    <DollarSign className="w-5 h-5 text-amber-600" />
                  </div>
                  <div>
                    <p className="text-2xl font-bold">{stats.revenue.toFixed(0)}</p>
                    <p className="text-xs text-slate-500">Revenue (MAD)</p>
                  </div>
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-violet-100 flex items-center justify-center">
                    <Battery className="w-5 h-5 text-violet-600" />
                  </div>
                  <div>
                    <p className="text-2xl font-bold">{stats.energy.toFixed(1)}</p>
                    <p className="text-xs text-slate-500">kWh Delivered</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Filters */}
          <div className="flex flex-col md:flex-row gap-4 mb-6">
            <div className="relative flex-1 max-w-md">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
              <Input
                placeholder="Search by station or user..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-10"
                data-testid="search-sessions"
              />
            </div>
            <Select value={statusFilter} onValueChange={setStatusFilter}>
              <SelectTrigger className="w-[180px]" data-testid="status-filter">
                <Filter className="w-4 h-4 mr-2" />
                <SelectValue placeholder="Filter by status" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Status</SelectItem>
                <SelectItem value="charging">Charging</SelectItem>
                <SelectItem value="completed">Completed</SelectItem>
                <SelectItem value="pending">Pending</SelectItem>
                <SelectItem value="failed">Failed</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {/* Sessions Table */}
          <Card>
            <CardContent className="p-0">
              {loading ? (
                <div className="p-8 text-center">
                  <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-b-2 border-indigo-600 mx-auto"></div>
                </div>
              ) : filteredSessions.length === 0 ? (
                <div className="p-8 text-center">
                  <Activity className="w-12 h-12 mx-auto text-slate-300 mb-4" />
                  <h3 className="text-lg font-medium text-slate-700">No sessions found</h3>
                  <p className="text-slate-500">Charging sessions will appear here</p>
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead className="bg-slate-50 border-b">
                      <tr>
                        <th className="text-left px-6 py-3 text-xs font-medium text-slate-500 uppercase">Session ID</th>
                        <th className="text-left px-6 py-3 text-xs font-medium text-slate-500 uppercase">User</th>
                        <th className="text-left px-6 py-3 text-xs font-medium text-slate-500 uppercase">Station</th>
                        <th className="text-left px-6 py-3 text-xs font-medium text-slate-500 uppercase">Status</th>
                        <th className="text-left px-6 py-3 text-xs font-medium text-slate-500 uppercase">Duration</th>
                        <th className="text-left px-6 py-3 text-xs font-medium text-slate-500 uppercase">Energy</th>
                        <th className="text-left px-6 py-3 text-xs font-medium text-slate-500 uppercase">Amount</th>
                        <th className="text-left px-6 py-3 text-xs font-medium text-slate-500 uppercase">Started</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y">
                      {filteredSessions.map((session) => (
                        <tr key={session.id} className="hover:bg-slate-50" data-testid={`session-row-${session.id}`}>
                          <td className="px-6 py-4 text-sm font-mono text-slate-600">
                            {session.id.substring(0, 8)}...
                          </td>
                          <td className="px-6 py-4 text-sm">
                            {session.is_guest_session ? (
                              <span className="text-slate-500">Guest</span>
                            ) : (
                              <span className="font-medium">{session.user_id?.substring(0, 8)}...</span>
                            )}
                          </td>
                          <td className="px-6 py-4 text-sm text-slate-600">
                            {session.station_id?.substring(0, 8)}...
                          </td>
                          <td className="px-6 py-4">
                            <Badge className={getStatusBadge(session.status)}>
                              {session.status}
                            </Badge>
                          </td>
                          <td className="px-6 py-4 text-sm">
                            {formatDuration(session.start_time, session.end_time)}
                          </td>
                          <td className="px-6 py-4 text-sm font-medium">
                            {session.energy_delivered_kwh?.toFixed(2) || 0} kWh
                          </td>
                          <td className="px-6 py-4 text-sm font-semibold text-emerald-600">
                            {session.total_amount?.toFixed(2) || 0} MAD
                          </td>
                          <td className="px-6 py-4 text-sm text-slate-500">
                            {session.start_time ? new Date(session.start_time).toLocaleString() : '-'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>
        </main>
      </div>
    </div>
  );
};

export default SessionsList;
