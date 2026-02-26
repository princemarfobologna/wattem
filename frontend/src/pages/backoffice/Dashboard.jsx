import React, { useState, useEffect, useMemo } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { apiClient, useAuth } from '@/App';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { Button } from '@/components/ui/button';
import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet';
import L from 'leaflet';
import { 
  LayoutDashboard, MapPin, Zap, Users, Settings, LogOut,
  Activity, TrendingUp, Battery, AlertCircle, ChevronRight,
  Menu, X, DollarSign, Clock, BarChart3, Server, Calendar
} from 'lucide-react';

// Fix Leaflet default markers
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
});

const createMarkerIcon = (status) => {
  const colors = { available: '#10B981', charging: '#3B82F6', busy: '#F59E0B', offline: '#EF4444' };
  return L.divIcon({
    className: 'custom-marker',
    html: `<div style="width:24px;height:24px;background:${colors[status] || '#64748B'};border:2px solid white;border-radius:50%;box-shadow:0 2px 4px rgba(0,0,0,0.2);"></div>`,
    iconSize: [24, 24],
    iconAnchor: [12, 12],
  });
};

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

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <>
      {/* Mobile Overlay */}
      {isOpen && (
        <div 
          className="fixed inset-0 bg-black/50 z-40 lg:hidden"
          onClick={onClose}
        />
      )}

      {/* Sidebar */}
      <aside className={`
        fixed top-0 left-0 h-full w-64 sidebar z-50
        transform transition-transform duration-300 lg:translate-x-0
        ${isOpen ? 'translate-x-0' : '-translate-x-full'}
      `}>
        <div className="flex flex-col h-full p-4">
          {/* Logo */}
          <div className="flex items-center gap-3 mb-8 px-2">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center">
              <Zap className="w-6 h-6 text-white" />
            </div>
            <span className="text-xl font-heading font-bold text-white">WATTSC</span>
            <button className="ml-auto lg:hidden text-slate-400" onClick={onClose}>
              <X className="w-6 h-6" />
            </button>
          </div>

          {/* User Info */}
          <div className="flex items-center gap-3 mb-6 px-2 py-3 rounded-xl bg-white/5">
            <Avatar className="w-10 h-10">
              <AvatarImage src={user?.avatar_url} />
              <AvatarFallback className="bg-indigo-600 text-white">
                {user?.full_name?.charAt(0) || 'U'}
              </AvatarFallback>
            </Avatar>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-white truncate">{user?.full_name}</p>
              <p className="text-xs text-slate-400 capitalize">{user?.role}</p>
            </div>
          </div>

          {/* Navigation */}
          <nav className="flex-1 space-y-1">
            {menuItems.map((item) => {
              if (item.adminOnly && user?.role !== 'admin') return null;
              const isActive = location.pathname === item.path;
              return (
                <Link
                  key={item.path}
                  to={item.path}
                  className={`sidebar-item ${isActive ? 'active' : ''}`}
                  onClick={onClose}
                  data-testid={`nav-${item.label.toLowerCase()}`}
                >
                  <item.icon className="w-5 h-5" />
                  {item.label}
                </Link>
              );
            })}
          </nav>

          {/* Logout */}
          <button 
            className="sidebar-item text-red-400 hover:text-red-300 hover:bg-red-500/10"
            onClick={handleLogout}
            data-testid="sidebar-logout"
          >
            <LogOut className="w-5 h-5" />
            Sign Out
          </button>
        </div>
      </aside>
    </>
  );
};

// KPI Card Component
const KPICard = ({ title, value, subtitle, icon: Icon, trend, color = 'indigo' }) => {
  const colorClasses = {
    indigo: 'from-indigo-500 to-violet-500',
    emerald: 'from-emerald-500 to-teal-500',
    amber: 'from-amber-500 to-orange-500',
    blue: 'from-blue-500 to-cyan-500',
  };

  return (
    <Card className="kpi-card overflow-hidden">
      <CardContent className="p-6">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-sm font-medium text-slate-500">{title}</p>
            <p className="text-3xl font-bold mt-1">{value}</p>
            <p className="text-sm text-slate-500 mt-1">{subtitle}</p>
          </div>
          <div className={`w-12 h-12 rounded-xl bg-gradient-to-br ${colorClasses[color]} flex items-center justify-center`}>
            <Icon className="w-6 h-6 text-white" />
          </div>
        </div>
        {trend && (
          <div className="flex items-center gap-1 mt-3">
            <TrendingUp className="w-4 h-4 text-emerald-500" />
            <span className="text-sm text-emerald-600 font-medium">{trend}</span>
          </div>
        )}
      </CardContent>
    </Card>
  );
};

const Dashboard = () => {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [kpis, setKpis] = useState(null);
  const [stations, setStations] = useState([]);
  const [recentSessions, setRecentSessions] = useState([]);
  const [loading, setLoading] = useState(true);
  const { user } = useAuth();

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    try {
      const [kpisRes, stationsRes, sessionsRes] = await Promise.all([
        apiClient.get('/admin/dashboard'),
        apiClient.get('/stations'),
        apiClient.get('/admin/sessions/recent')
      ]);
      setKpis(kpisRes.data);
      setStations(stationsRes.data);
      setRecentSessions(sessionsRes.data);
    } catch (error) {
      console.error('Error fetching dashboard data:', error);
    } finally {
      setLoading(false);
    }
  };

  const stationsByCity = useMemo(() => {
    const grouped = {};
    stations.forEach(s => {
      const city = s.location?.city || 'Unknown';
      grouped[city] = (grouped[city] || 0) + 1;
    });
    return Object.entries(grouped).map(([city, count]) => ({ city, count }));
  }, [stations]);

  const onlinePercent = kpis ? Math.round((kpis.online_connectors / Math.max(kpis.total_connectors, 1)) * 100) : 0;

  return (
    <div className="min-h-screen bg-slate-50">
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      {/* Main Content */}
      <div className="lg:ml-64">
        {/* Header */}
        <header className="bg-white border-b border-slate-200 sticky top-0 z-30">
          <div className="flex items-center justify-between px-4 lg:px-8 h-16">
            <div className="flex items-center gap-4">
              <button 
                className="lg:hidden p-2 hover:bg-slate-100 rounded-lg"
                onClick={() => setSidebarOpen(true)}
              >
                <Menu className="w-6 h-6" />
              </button>
              <div>
                <h1 className="text-xl font-heading font-bold">Dashboard</h1>
                <p className="text-sm text-slate-500">
                  Updated @ {new Date().toLocaleTimeString()}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <Button variant="outline" size="sm" onClick={fetchDashboardData}>
                Refresh
              </Button>
            </div>
          </div>
        </header>

        {/* Content */}
        <main className="p-4 lg:p-8">
          {loading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
              {[1, 2, 3, 4].map(i => (
                <Card key={i} className="animate-pulse">
                  <CardContent className="p-6">
                    <div className="h-20 bg-slate-200 rounded"></div>
                  </CardContent>
                </Card>
              ))}
            </div>
          ) : (
            <>
              {/* KPI Cards */}
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
                <KPICard
                  title="Total Stations"
                  value={kpis?.total_stations || 0}
                  subtitle={`${kpis?.online_connectors || 0} connectors online`}
                  icon={MapPin}
                  trend={`${onlinePercent}% online`}
                  color="indigo"
                />
                <KPICard
                  title="Active Sessions"
                  value={kpis?.active_sessions || 0}
                  subtitle={`${kpis?.total_sessions || 0} total sessions`}
                  icon={Activity}
                  color="blue"
                />
                <KPICard
                  title="Total Revenue"
                  value={`${(kpis?.total_revenue || 0).toLocaleString()} DH`}
                  subtitle="All time earnings"
                  icon={DollarSign}
                  trend="15% this month"
                  color="emerald"
                />
                <KPICard
                  title="Energy Delivered"
                  value={`${(kpis?.total_energy_kwh || 0).toLocaleString()}`}
                  subtitle="kWh total"
                  icon={Battery}
                  trend="20% growth"
                  color="amber"
                />
              </div>

              {/* Charts and Map Row */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
                {/* Connector Status */}
                <Card>
                  <CardHeader>
                    <CardTitle className="text-base">Connector Status</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-4">
                      <div>
                        <div className="flex justify-between text-sm mb-1">
                          <span className="text-slate-600">Online</span>
                          <span className="font-medium">{onlinePercent}%</span>
                        </div>
                        <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
                          <div 
                            className="h-full bg-emerald-500 rounded-full transition-all"
                            style={{ width: `${onlinePercent}%` }}
                          />
                        </div>
                      </div>
                      <div className="grid grid-cols-2 gap-4">
                        <div className="p-3 bg-emerald-50 rounded-lg">
                          <p className="text-2xl font-bold text-emerald-700">
                            {stations.reduce((acc, s) => acc + s.connectors?.filter(c => c.status === 'available').length, 0)}
                          </p>
                          <p className="text-xs text-emerald-600">Available</p>
                        </div>
                        <div className="p-3 bg-blue-50 rounded-lg">
                          <p className="text-2xl font-bold text-blue-700">
                            {stations.reduce((acc, s) => acc + s.connectors?.filter(c => c.status === 'charging').length, 0)}
                          </p>
                          <p className="text-xs text-blue-600">Charging</p>
                        </div>
                        <div className="p-3 bg-amber-50 rounded-lg">
                          <p className="text-2xl font-bold text-amber-700">
                            {stations.reduce((acc, s) => acc + s.connectors?.filter(c => c.status === 'busy').length, 0)}
                          </p>
                          <p className="text-xs text-amber-600">Busy</p>
                        </div>
                        <div className="p-3 bg-red-50 rounded-lg">
                          <p className="text-2xl font-bold text-red-700">
                            {stations.reduce((acc, s) => acc + s.connectors?.filter(c => c.status === 'offline' || c.status === 'faulted').length, 0)}
                          </p>
                          <p className="text-xs text-red-600">Offline</p>
                        </div>
                      </div>
                    </div>
                  </CardContent>
                </Card>

                {/* Connector Types */}
                <Card>
                  <CardHeader>
                    <CardTitle className="text-base">Connector Types</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-3">
                      {['CCS2', 'Type2', 'CHAdeMO'].map(type => {
                        const count = stations.reduce(
                          (acc, s) => acc + s.connectors?.filter(c => c.connector_type === type).length,
                          0
                        );
                        return (
                          <div key={type} className="flex items-center justify-between p-3 bg-slate-50 rounded-lg">
                            <div className="flex items-center gap-3">
                              <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${
                                type === 'CCS2' ? 'bg-blue-100 text-blue-600' :
                                type === 'Type2' ? 'bg-emerald-100 text-emerald-600' :
                                'bg-amber-100 text-amber-600'
                              }`}>
                                <Zap className="w-5 h-5" />
                              </div>
                              <span className="font-medium">{type}</span>
                            </div>
                            <span className="text-lg font-bold">{count}</span>
                          </div>
                        );
                      })}
                    </div>
                  </CardContent>
                </Card>

                {/* Quick Stats */}
                <Card>
                  <CardHeader>
                    <CardTitle className="text-base">Quick Stats</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-4">
                      <div className="flex items-center justify-between p-3 bg-slate-50 rounded-lg">
                        <div className="flex items-center gap-3">
                          <Users className="w-5 h-5 text-indigo-500" />
                          <span className="text-sm">Total Hosts</span>
                        </div>
                        <span className="font-bold">{kpis?.total_hosts || 0}</span>
                      </div>
                      <div className="flex items-center justify-between p-3 bg-slate-50 rounded-lg">
                        <div className="flex items-center gap-3">
                          <AlertCircle className="w-5 h-5 text-red-500" />
                          <span className="text-sm">Issues</span>
                        </div>
                        <span className="font-bold text-red-600">{kpis?.issues_count || 0}</span>
                      </div>
                      <div className="flex items-center justify-between p-3 bg-slate-50 rounded-lg">
                        <div className="flex items-center gap-3">
                          <DollarSign className="w-5 h-5 text-emerald-500" />
                          <span className="text-sm">WATT.MA Share</span>
                        </div>
                        <span className="font-bold text-emerald-600">
                          {((kpis?.total_revenue || 0) * 0.15).toFixed(0)} DH
                        </span>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </div>

              {/* Map and Sessions Row */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Network Map */}
                <Card>
                  <CardHeader>
                    <CardTitle className="text-base flex items-center justify-between">
                      Network Map - Morocco
                      <Badge variant="outline">{stations.length} stations</Badge>
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="p-0">
                    <div className="h-80 rounded-b-xl overflow-hidden">
                      <MapContainer
                        center={[31.7917, -7.0926]}
                        zoom={5}
                        className="h-full w-full"
                        zoomControl={false}
                      >
                        <TileLayer
                          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                          attribution='&copy; OpenStreetMap'
                        />
                        {stations.map(station => (
                          <Marker
                            key={station.id}
                            position={[station.location?.latitude || 0, station.location?.longitude || 0]}
                            icon={createMarkerIcon(station.connectors?.[0]?.status || 'offline')}
                          >
                            <Popup>
                              <div className="p-1">
                                <p className="font-semibold">{station.name}</p>
                                <p className="text-xs text-slate-500">{station.location?.city}</p>
                              </div>
                            </Popup>
                          </Marker>
                        ))}
                      </MapContainer>
                    </div>
                    {/* City Legend */}
                    <div className="p-4 border-t">
                      <div className="flex flex-wrap gap-3">
                        {stationsByCity.slice(0, 6).map(({ city, count }) => (
                          <div key={city} className="flex items-center gap-2 text-sm">
                            <span className="font-medium">{city}</span>
                            <Badge variant="outline">{count}</Badge>
                          </div>
                        ))}
                      </div>
                    </div>
                  </CardContent>
                </Card>

                {/* Recent Sessions */}
                <Card>
                  <CardHeader>
                    <CardTitle className="text-base flex items-center justify-between">
                      Recent Sessions
                      <Link to="/backoffice/sessions" className="text-sm text-indigo-600 font-normal flex items-center">
                        View all <ChevronRight className="w-4 h-4" />
                      </Link>
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    {recentSessions.length === 0 ? (
                      <p className="text-center text-slate-500 py-8">No recent sessions</p>
                    ) : (
                      <div className="overflow-x-auto">
                        <table className="w-full">
                          <thead>
                            <tr className="text-left text-sm text-slate-500 border-b">
                              <th className="pb-3 font-medium">User</th>
                              <th className="pb-3 font-medium">Station</th>
                              <th className="pb-3 font-medium">Energy</th>
                              <th className="pb-3 font-medium">Revenue</th>
                              <th className="pb-3 font-medium">Status</th>
                            </tr>
                          </thead>
                          <tbody className="text-sm">
                            {recentSessions.slice(0, 8).map((session) => (
                              <tr key={session.id} className="border-b last:border-0">
                                <td className="py-3">{session.user_name || 'Guest'}</td>
                                <td className="py-3 text-slate-600">{session.station_name}</td>
                                <td className="py-3">{session.energy_delivered_kwh?.toFixed(1) || 0} kWh</td>
                                <td className="py-3 font-medium">{session.total_amount?.toFixed(0) || 0} DH</td>
                                <td className="py-3">
                                  <Badge className={
                                    session.status === 'completed' ? 'bg-emerald-100 text-emerald-700' :
                                    session.status === 'charging' ? 'bg-blue-100 text-blue-700' :
                                    'bg-slate-100 text-slate-700'
                                  }>
                                    {session.status}
                                  </Badge>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </CardContent>
                </Card>
              </div>
            </>
          )}
        </main>
      </div>
    </div>
  );
};

export default Dashboard;
