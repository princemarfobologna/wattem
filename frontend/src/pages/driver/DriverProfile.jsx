import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { apiClient, useAuth } from '@/App';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { toast } from 'sonner';
import { 
  User, Settings, CreditCard, Zap, Clock, ChevronRight,
  LogOut, Home, Map, Crown, Shield
} from 'lucide-react';

const DriverProfile = () => {
  const { user, logout } = useAuth();
  const [sessions, setSessions] = useState([]);
  const [subscription, setSubscription] = useState(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [sessionsRes, subRes] = await Promise.all([
        apiClient.get('/sessions?limit=5'),
        apiClient.get('/subscriptions/my-subscription')
      ]);
      setSessions(sessionsRes.data);
      setSubscription(subRes.data);
    } catch (error) {
      console.error('Error fetching data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
    toast.success('Logged out successfully');
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'completed': return 'bg-emerald-100 text-emerald-700';
      case 'charging': return 'bg-blue-100 text-blue-700';
      case 'failed': return 'bg-red-100 text-red-700';
      default: return 'bg-slate-100 text-slate-700';
    }
  };

  const getPlanBadge = (plan) => {
    switch (plan) {
      case 'premium': return 'subscription-badge premium';
      case 'enterprise': return 'subscription-badge enterprise';
      case 'basic': return 'subscription-badge';
      default: return 'bg-slate-100 text-slate-700 px-3 py-1 rounded-full text-xs font-medium';
    }
  };

  const totalEnergy = sessions
    .filter(s => s.status === 'completed')
    .reduce((acc, s) => acc + (s.energy_delivered_kwh || 0), 0);
  
  const totalSpent = sessions
    .filter(s => s.status === 'completed')
    .reduce((acc, s) => acc + (s.total_amount || 0), 0);

  return (
    <div className="min-h-screen bg-slate-50 pb-20">
      {/* Header */}
      <div className="bg-gradient-to-r from-indigo-600 to-violet-600 text-white pt-12 pb-20 px-4">
        <div className="flex items-center gap-4">
          <Avatar className="w-20 h-20 border-4 border-white/30">
            <AvatarImage src={user?.avatar_url} />
            <AvatarFallback className="bg-white/20 text-2xl">
              {user?.full_name?.charAt(0) || 'U'}
            </AvatarFallback>
          </Avatar>
          <div>
            <h1 className="text-2xl font-heading font-bold">{user?.full_name}</h1>
            <p className="text-indigo-200">{user?.email}</p>
            <div className="mt-2">
              <span className={getPlanBadge(subscription?.plan || 'free')}>
                {(subscription?.plan || 'free').toUpperCase()}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="px-4 -mt-12 relative z-10">
        <div className="grid grid-cols-2 gap-4">
          <Card className="bg-white shadow-lg">
            <CardContent className="p-4 text-center">
              <Zap className="w-8 h-8 mx-auto mb-2 text-emerald-500" />
              <p className="text-2xl font-bold">{totalEnergy.toFixed(1)}</p>
              <p className="text-sm text-slate-500">kWh Charged</p>
            </CardContent>
          </Card>
          <Card className="bg-white shadow-lg">
            <CardContent className="p-4 text-center">
              <CreditCard className="w-8 h-8 mx-auto mb-2 text-indigo-500" />
              <p className="text-2xl font-bold">{totalSpent.toFixed(0)}</p>
              <p className="text-sm text-slate-500">MAD Spent</p>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Menu Items */}
      <div className="px-4 mt-6 space-y-4">
        {/* Subscription */}
        <Card className="cursor-pointer hover:shadow-md transition-shadow" onClick={() => navigate('/app/subscription')}>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-full bg-amber-100 flex items-center justify-center">
                  <Crown className="w-5 h-5 text-amber-600" />
                </div>
                <div>
                  <p className="font-semibold">Subscription</p>
                  <p className="text-sm text-slate-500">
                    {subscription?.is_active ? `${subscription.plan} Plan Active` : 'Upgrade your plan'}
                  </p>
                </div>
              </div>
              <ChevronRight className="w-5 h-5 text-slate-400" />
            </div>
          </CardContent>
        </Card>

        {/* Recent Sessions */}
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-base flex items-center justify-between">
              Recent Sessions
              <Link to="/app/sessions" className="text-sm text-indigo-600 font-normal">View all</Link>
            </CardTitle>
          </CardHeader>
          <CardContent className="p-4 pt-0">
            {loading ? (
              <div className="space-y-3">
                {[1, 2, 3].map(i => (
                  <div key={i} className="h-16 bg-slate-100 rounded-lg animate-pulse"></div>
                ))}
              </div>
            ) : sessions.length === 0 ? (
              <p className="text-center text-slate-500 py-4">No charging sessions yet</p>
            ) : (
              <div className="space-y-3">
                {sessions.slice(0, 3).map((session) => (
                  <div key={session.id} className="flex items-center justify-between py-2 border-b last:border-0">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-lg bg-slate-100 flex items-center justify-center">
                        <Zap className="w-5 h-5 text-slate-600" />
                      </div>
                      <div>
                        <p className="font-medium text-sm">{session.energy_delivered_kwh?.toFixed(1) || 0} kWh</p>
                        <p className="text-xs text-slate-500">
                          {new Date(session.created_at).toLocaleDateString()}
                        </p>
                      </div>
                    </div>
                    <div className="text-right">
                      <Badge className={getStatusColor(session.status)}>
                        {session.status}
                      </Badge>
                      <p className="text-sm font-semibold mt-1">{session.total_amount?.toFixed(2) || 0} MAD</p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Settings */}
        <Card className="cursor-pointer hover:shadow-md transition-shadow">
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-full bg-slate-100 flex items-center justify-center">
                  <Settings className="w-5 h-5 text-slate-600" />
                </div>
                <div>
                  <p className="font-semibold">Settings</p>
                  <p className="text-sm text-slate-500">App preferences</p>
                </div>
              </div>
              <ChevronRight className="w-5 h-5 text-slate-400" />
            </div>
          </CardContent>
        </Card>

        {/* Logout */}
        <Button 
          variant="outline" 
          className="w-full h-12 text-red-600 border-red-200 hover:bg-red-50"
          onClick={handleLogout}
          data-testid="logout-btn"
        >
          <LogOut className="w-5 h-5 mr-2" />
          Sign Out
        </Button>
      </div>

      {/* Bottom Navigation */}
      <div className="mobile-nav">
        <div className="flex justify-around">
          <Link to="/app" className="mobile-nav-item">
            <Home className="w-6 h-6" />
            <span className="text-xs">Home</span>
          </Link>
          <Link to="/app/map" className="mobile-nav-item">
            <Map className="w-6 h-6" />
            <span className="text-xs">Map</span>
          </Link>
          <Link to="/app/profile" className="mobile-nav-item active">
            <User className="w-6 h-6" />
            <span className="text-xs">Profile</span>
          </Link>
        </div>
      </div>
    </div>
  );
};

export default DriverProfile;
