import React, { useState, useEffect, useCallback } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { apiClient, useAuth } from '@/App';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { toast } from 'sonner';
import {
  LayoutDashboard, MapPin, Zap, Users, Settings, LogOut,
  Activity, Menu, X, TrendingUp, TrendingDown, BarChart3,
  PieChart, Globe, DollarSign, Battery, Leaf, Calendar, Server, RefreshCw
} from 'lucide-react';

const AnalyticsDashboard = () => {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [timeRange, setTimeRange] = useState('month');
  
  const [overview, setOverview] = useState(null);
  const [revenue, setRevenue] = useState(null);
  const [energy, setEnergy] = useState(null);
  const [geographic, setGeographic] = useState(null);
  const [realtime, setRealtime] = useState(null);

  const menuItems = [
    { icon: LayoutDashboard, label: 'Dashboard', path: '/backoffice/dashboard' },
    { icon: MapPin, label: 'Stations', path: '/backoffice/stations' },
    { icon: Activity, label: 'Sessions', path: '/backoffice/sessions' },
    { icon: Calendar, label: 'Reservations', path: '/backoffice/reservations' },
    { icon: BarChart3, label: 'Analytics', path: '/backoffice/analytics' },
    { icon: Server, label: 'OCPP / CitrineOS', path: '/backoffice/ocpp' },
    { icon: Users, label: 'Users', path: '/backoffice/users', adminOnly: true },
    { icon: Settings, label: 'Settings', path: '/backoffice/settings' },
  ];

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [overviewRes, revenueRes, energyRes, geoRes, realtimeRes] = await Promise.all([
        apiClient.get(`/analytics/overview?time_range=${timeRange}`),
        apiClient.get(`/analytics/revenue?time_range=${timeRange}`),
        apiClient.get(`/analytics/energy?time_range=${timeRange}`),
        apiClient.get('/analytics/geographic'),
        apiClient.get('/analytics/realtime')
      ]);
      
      setOverview(overviewRes.data);
      setRevenue(revenueRes.data);
      setEnergy(energyRes.data);
      setGeographic(geoRes.data);
      setRealtime(realtimeRes.data);
    } catch (error) {
      console.error('Failed to fetch analytics:', error);
      toast.error('Failed to load analytics data');
    } finally {
      setLoading(false);
    }
  }, [timeRange]);

  useEffect(() => {
    fetchData();
    // Refresh realtime data every 30 seconds
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, [fetchData]);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-900">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-violet-500"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-900">
      {/* Sidebar */}
      {sidebarOpen && (
        <div className="fixed inset-0 bg-black/50 z-40 lg:hidden" onClick={() => setSidebarOpen(false)} />
      )}
      <aside className={`fixed top-0 left-0 h-full w-64 sidebar z-50 transform transition-transform duration-300 lg:translate-x-0 ${sidebarOpen ? 'translate-x-0' : '-translate-x-full'}`}>
        <div className="flex flex-col h-full p-4">
          <div className="flex items-center gap-3 mb-8 px-2">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center">
              <Zap className="w-6 h-6 text-white" />
            </div>
            <span className="text-xl font-heading font-bold text-white">WATTSC</span>
            <button className="ml-auto lg:hidden text-slate-400" onClick={() => setSidebarOpen(false)}>
              <X className="w-6 h-6" />
            </button>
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
                <Link
                  key={item.path}
                  to={item.path}
                  className={`flex items-center gap-3 px-3 py-2.5 rounded-lg transition-all ${
                    isActive ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:bg-white/5 hover:text-white'
                  }`}
                >
                  <item.icon className="w-5 h-5" />
                  <span className="text-sm font-medium">{item.label}</span>
                </Link>
              );
            })}
          </nav>
          
          <button onClick={handleLogout} className="flex items-center gap-3 px-3 py-2.5 text-slate-400 hover:bg-white/5 hover:text-white rounded-lg transition-all mt-auto">
            <LogOut className="w-5 h-5" />
            <span className="text-sm font-medium">Sign Out</span>
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="lg:ml-64">
        <header className="sticky top-0 z-30 bg-slate-900/80 backdrop-blur-xl border-b border-slate-700/50">
          <div className="flex items-center justify-between px-4 sm:px-6 lg:px-8 h-16">
            <div className="flex items-center gap-4">
              <button onClick={() => setSidebarOpen(true)} className="lg:hidden text-slate-400 hover:text-white">
                <Menu className="w-6 h-6" />
              </button>
              <h1 className="text-xl font-heading font-bold text-white">Advanced Analytics</h1>
            </div>
            <div className="flex items-center gap-4">
              <select
                value={timeRange}
                onChange={(e) => setTimeRange(e.target.value)}
                className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-1.5 text-white text-sm"
                data-testid="time-range-select"
              >
                <option value="today">Today</option>
                <option value="week">This Week</option>
                <option value="month">This Month</option>
                <option value="quarter">This Quarter</option>
                <option value="year">This Year</option>
              </select>
              <Button variant="ghost" size="icon" onClick={fetchData}>
                <RefreshCw className="h-5 w-5 text-slate-400" />
              </Button>
            </div>
          </div>
        </header>

        <main className="p-4 sm:p-6 lg:p-8 space-y-6">
          {/* Real-time Stats */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4" data-testid="realtime-stats">
            <Card className="bg-gradient-to-br from-green-600/20 to-green-800/20 border-green-700/50">
              <CardContent className="p-4">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg bg-green-600/20">
                    <Activity className="w-5 h-5 text-green-400" />
                  </div>
                  <div>
                    <p className="text-sm text-green-300/80">Active Sessions</p>
                    <p className="text-2xl font-bold text-white">{realtime?.active_sessions || 0}</p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="bg-gradient-to-br from-blue-600/20 to-blue-800/20 border-blue-700/50">
              <CardContent className="p-4">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg bg-blue-600/20">
                    <Battery className="w-5 h-5 text-blue-400" />
                  </div>
                  <div>
                    <p className="text-sm text-blue-300/80">Connectors Used</p>
                    <p className="text-2xl font-bold text-white">
                      {realtime?.connectors?.charging || 0}/{realtime?.connectors?.total || 0}
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="bg-gradient-to-br from-violet-600/20 to-violet-800/20 border-violet-700/50">
              <CardContent className="p-4">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg bg-violet-600/20">
                    <DollarSign className="w-5 h-5 text-violet-400" />
                  </div>
                  <div>
                    <p className="text-sm text-violet-300/80">Today's Revenue</p>
                    <p className="text-2xl font-bold text-white">{realtime?.today?.revenue?.toFixed(2) || '0.00'} MAD</p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="bg-gradient-to-br from-emerald-600/20 to-emerald-800/20 border-emerald-700/50">
              <CardContent className="p-4">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg bg-emerald-600/20">
                    <Zap className="w-5 h-5 text-emerald-400" />
                  </div>
                  <div>
                    <p className="text-sm text-emerald-300/80">Today's Energy</p>
                    <p className="text-2xl font-bold text-white">{realtime?.today?.energy_kwh?.toFixed(2) || '0.00'} kWh</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Overview Stats */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6" data-testid="overview-stats">
            <Card className="bg-slate-800 border-slate-700">
              <CardHeader className="pb-2">
                <CardTitle className="text-white text-lg flex items-center gap-2">
                  <DollarSign className="w-5 h-5 text-violet-400" />
                  Revenue Overview
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold text-white mb-2">
                  {overview?.summary?.total_revenue?.toFixed(2) || '0.00'} MAD
                </p>
                <p className="text-sm text-slate-400">
                  Avg {overview?.averages?.revenue_per_session?.toFixed(2) || '0'} MAD/session
                </p>
              </CardContent>
            </Card>

            <Card className="bg-slate-800 border-slate-700">
              <CardHeader className="pb-2">
                <CardTitle className="text-white text-lg flex items-center gap-2">
                  <Zap className="w-5 h-5 text-green-400" />
                  Energy Delivered
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold text-white mb-2">
                  {overview?.summary?.total_energy_kwh?.toFixed(2) || '0.00'} kWh
                </p>
                <p className="text-sm text-slate-400">
                  {overview?.summary?.total_sessions || 0} total sessions
                </p>
              </CardContent>
            </Card>

            <Card className="bg-slate-800 border-slate-700">
              <CardHeader className="pb-2">
                <CardTitle className="text-white text-lg flex items-center gap-2">
                  <Leaf className="w-5 h-5 text-emerald-400" />
                  Environmental Impact
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold text-white mb-2">
                  {energy?.environmental_impact?.co2_saved_kg?.toFixed(0) || '0'} kg
                </p>
                <p className="text-sm text-slate-400">
                  CO₂ saved (~{energy?.environmental_impact?.trees_equivalent?.toFixed(0) || '0'} trees)
                </p>
              </CardContent>
            </Card>
          </div>

          {/* Geographic Distribution */}
          <Card className="bg-slate-800 border-slate-700" data-testid="geographic-card">
            <CardHeader>
              <CardTitle className="text-white flex items-center gap-2">
                <Globe className="w-5 h-5 text-blue-400" />
                Geographic Distribution
              </CardTitle>
              <CardDescription className="text-slate-400">Revenue and usage by city</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="text-left border-b border-slate-700">
                      <th className="pb-3 text-sm font-medium text-slate-400">City</th>
                      <th className="pb-3 text-sm font-medium text-slate-400">Stations</th>
                      <th className="pb-3 text-sm font-medium text-slate-400">Sessions</th>
                      <th className="pb-3 text-sm font-medium text-slate-400">Energy (kWh)</th>
                      <th className="pb-3 text-sm font-medium text-slate-400">Revenue (MAD)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-700">
                    {geographic?.by_city?.map((city, index) => (
                      <tr key={city.city} className="hover:bg-slate-700/30">
                        <td className="py-3">
                          <div className="flex items-center gap-2">
                            {index === 0 && <Badge className="bg-yellow-500/20 text-yellow-400 text-xs">Top</Badge>}
                            <span className="text-white font-medium">{city.city}</span>
                          </div>
                        </td>
                        <td className="py-3 text-slate-300">{city.stations}</td>
                        <td className="py-3 text-slate-300">{city.sessions || 0}</td>
                        <td className="py-3 text-slate-300">{city.energy_kwh?.toFixed(2) || '0.00'}</td>
                        <td className="py-3 text-green-400 font-medium">{city.revenue?.toFixed(2) || '0.00'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>

          {/* Top Stations */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <Card className="bg-slate-800 border-slate-700" data-testid="top-revenue-stations">
              <CardHeader>
                <CardTitle className="text-white flex items-center gap-2">
                  <TrendingUp className="w-5 h-5 text-green-400" />
                  Top Revenue Stations
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {revenue?.top_stations?.slice(0, 5).map((station, index) => (
                    <div key={station.station_id} className="flex items-center justify-between p-3 bg-slate-700/30 rounded-lg">
                      <div className="flex items-center gap-3">
                        <span className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold ${
                          index === 0 ? 'bg-yellow-500 text-black' :
                          index === 1 ? 'bg-slate-400 text-black' :
                          index === 2 ? 'bg-amber-600 text-white' :
                          'bg-slate-600 text-white'
                        }`}>
                          {index + 1}
                        </span>
                        <span className="text-white font-medium">{station.station_name}</span>
                      </div>
                      <span className="text-green-400 font-bold">{station.revenue?.toFixed(2)} MAD</span>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            <Card className="bg-slate-800 border-slate-700" data-testid="top-energy-stations">
              <CardHeader>
                <CardTitle className="text-white flex items-center gap-2">
                  <Zap className="w-5 h-5 text-blue-400" />
                  Top Energy Stations
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {energy?.top_stations?.slice(0, 5).map((station, index) => (
                    <div key={station.station_id} className="flex items-center justify-between p-3 bg-slate-700/30 rounded-lg">
                      <div className="flex items-center gap-3">
                        <span className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold ${
                          index === 0 ? 'bg-yellow-500 text-black' :
                          index === 1 ? 'bg-slate-400 text-black' :
                          index === 2 ? 'bg-amber-600 text-white' :
                          'bg-slate-600 text-white'
                        }`}>
                          {index + 1}
                        </span>
                        <span className="text-white font-medium">{station.station_name}</span>
                      </div>
                      <span className="text-blue-400 font-bold">{station.energy_kwh?.toFixed(2)} kWh</span>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
        </main>
      </div>
    </div>
  );
};

export default AnalyticsDashboard;
