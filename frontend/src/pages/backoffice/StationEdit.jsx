import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, useLocation, Link } from 'react-router-dom';
import { apiClient, useAuth } from '@/App';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Checkbox } from '@/components/ui/checkbox';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { toast } from 'sonner';
import { 
  LayoutDashboard, MapPin, Zap, Users, Settings, LogOut,
  Activity, ChevronLeft, Plus, Trash2, Save, Menu, X, Calendar, Server
} from 'lucide-react';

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
              const isActive = location.pathname.startsWith(item.path);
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

const StationEdit = () => {
  const { stationId } = useParams();
  const isNew = !stationId || stationId === 'new';
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [loading, setLoading] = useState(!isNew);
  const [saving, setSaving] = useState(false);
  const navigate = useNavigate();

  const [formData, setFormData] = useState({
    name: '',
    location: { latitude: 33.5715, longitude: -7.6471, address: '', city: '', country: 'Morocco' },
    connectors: [],
    amenities: [],
    payment_methods: ['stripe'],
    opening_hours: '24/7',
    description: '',
    images: []
  });

  const connectorTypes = ['Type1', 'Type2', 'CCS1', 'CCS2', 'CHAdeMO', 'Tesla'];
  const amenitiesList = ['WiFi', 'Restaurant', 'Coffee', 'Parking', 'Restroom', '24/7', 'Security', 'Shelter', 'Accessible'];
  const paymentMethods = ['stripe', 'cmi', 'subscription', 'qr_pay', 'at_station'];

  useEffect(() => {
    if (!isNew) {
      fetchStation();
    }
  }, [stationId]);

  const fetchStation = async () => {
    try {
      const response = await apiClient.get(`/stations/${stationId}`);
      setFormData(response.data);
    } catch (error) {
      toast.error('Failed to load station');
      navigate('/backoffice/stations');
    } finally {
      setLoading(false);
    }
  };

  const handleAddConnector = () => {
    setFormData({
      ...formData,
      connectors: [
        ...formData.connectors,
        { id: `temp_${Date.now()}`, connector_type: 'Type2', power_kw: 22, status: 'available', price_per_kwh: 2.5 }
      ]
    });
  };

  const handleRemoveConnector = (index) => {
    setFormData({
      ...formData,
      connectors: formData.connectors.filter((_, i) => i !== index)
    });
  };

  const handleConnectorChange = (index, field, value) => {
    const newConnectors = [...formData.connectors];
    newConnectors[index] = { ...newConnectors[index], [field]: value };
    setFormData({ ...formData, connectors: newConnectors });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);

    try {
      if (isNew) {
        await apiClient.post('/stations', formData);
        toast.success('Station created successfully');
      } else {
        await apiClient.put(`/stations/${stationId}`, formData);
        toast.success('Station updated successfully');
      }
      navigate('/backoffice/stations');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to save station');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-indigo-600"></div>
      </div>
    );
  }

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
              <button onClick={() => navigate('/backoffice/stations')} className="p-2 hover:bg-slate-100 rounded-lg">
                <ChevronLeft className="w-5 h-5" />
              </button>
              <h1 className="text-xl font-heading font-bold">{isNew ? 'Add Station' : 'Edit Station'}</h1>
            </div>
            <Button className="bg-indigo-600 hover:bg-indigo-700" onClick={handleSubmit} disabled={saving} data-testid="save-station-btn">
              {saving ? 'Saving...' : <><Save className="w-4 h-4 mr-2" />Save Station</>}
            </Button>
          </div>
        </header>

        <main className="p-4 lg:p-8 max-w-4xl">
          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Basic Info */}
            <Card>
              <CardHeader><CardTitle>Basic Information</CardTitle></CardHeader>
              <CardContent className="space-y-4">
                <div>
                  <Label htmlFor="name">Station Name *</Label>
                  <Input id="name" value={formData.name} onChange={(e) => setFormData({ ...formData, name: e.target.value })} placeholder="WATTSC Station - Location" required data-testid="station-name-input" />
                </div>
                <div>
                  <Label htmlFor="description">Description</Label>
                  <Textarea id="description" value={formData.description || ''} onChange={(e) => setFormData({ ...formData, description: e.target.value })} placeholder="Station description..." rows={3} />
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <Label htmlFor="opening_hours">Opening Hours</Label>
                    <Input id="opening_hours" value={formData.opening_hours} onChange={(e) => setFormData({ ...formData, opening_hours: e.target.value })} placeholder="24/7 or 08:00-22:00" />
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Location */}
            <Card>
              <CardHeader><CardTitle>Location</CardTitle></CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <Label htmlFor="latitude">Latitude *</Label>
                    <Input id="latitude" type="number" step="any" value={formData.location?.latitude || ''} onChange={(e) => setFormData({ ...formData, location: { ...formData.location, latitude: parseFloat(e.target.value) } })} required data-testid="latitude-input" />
                  </div>
                  <div>
                    <Label htmlFor="longitude">Longitude *</Label>
                    <Input id="longitude" type="number" step="any" value={formData.location?.longitude || ''} onChange={(e) => setFormData({ ...formData, location: { ...formData.location, longitude: parseFloat(e.target.value) } })} required data-testid="longitude-input" />
                  </div>
                </div>
                <div>
                  <Label htmlFor="address">Address</Label>
                  <Input id="address" value={formData.location?.address || ''} onChange={(e) => setFormData({ ...formData, location: { ...formData.location, address: e.target.value } })} placeholder="Street address" />
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <Label htmlFor="city">City *</Label>
                    <Input id="city" value={formData.location?.city || ''} onChange={(e) => setFormData({ ...formData, location: { ...formData.location, city: e.target.value } })} placeholder="Casablanca" required />
                  </div>
                  <div>
                    <Label htmlFor="country">Country</Label>
                    <Input id="country" value={formData.location?.country || 'Morocco'} onChange={(e) => setFormData({ ...formData, location: { ...formData.location, country: e.target.value } })} />
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Connectors */}
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle>Connectors</CardTitle>
                <Button type="button" variant="outline" size="sm" onClick={handleAddConnector} data-testid="add-connector-btn">
                  <Plus className="w-4 h-4 mr-2" />Add Connector
                </Button>
              </CardHeader>
              <CardContent className="space-y-4">
                {formData.connectors.length === 0 ? (
                  <p className="text-center text-slate-500 py-4">No connectors added. Click "Add Connector" to add one.</p>
                ) : (
                  formData.connectors.map((connector, index) => (
                    <div key={connector.id} className="p-4 border rounded-lg space-y-4">
                      <div className="flex items-center justify-between">
                        <span className="font-medium">Connector {index + 1}</span>
                        <Button type="button" variant="ghost" size="sm" className="text-red-600 hover:text-red-700" onClick={() => handleRemoveConnector(index)}>
                          <Trash2 className="w-4 h-4" />
                        </Button>
                      </div>
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                        <div>
                          <Label>Type</Label>
                          <Select value={connector.connector_type} onValueChange={(v) => handleConnectorChange(index, 'connector_type', v)}>
                            <SelectTrigger><SelectValue /></SelectTrigger>
                            <SelectContent>
                              {connectorTypes.map(t => <SelectItem key={t} value={t}>{t}</SelectItem>)}
                            </SelectContent>
                          </Select>
                        </div>
                        <div>
                          <Label>Power (kW)</Label>
                          <Input type="number" value={connector.power_kw} onChange={(e) => handleConnectorChange(index, 'power_kw', parseFloat(e.target.value))} />
                        </div>
                        <div>
                          <Label>Price/kWh (MAD)</Label>
                          <Input type="number" step="0.1" value={connector.price_per_kwh} onChange={(e) => handleConnectorChange(index, 'price_per_kwh', parseFloat(e.target.value))} />
                        </div>
                        <div>
                          <Label>Status</Label>
                          <Select value={connector.status} onValueChange={(v) => handleConnectorChange(index, 'status', v)}>
                            <SelectTrigger><SelectValue /></SelectTrigger>
                            <SelectContent>
                              <SelectItem value="available">Available</SelectItem>
                              <SelectItem value="charging">Charging</SelectItem>
                              <SelectItem value="busy">Busy</SelectItem>
                              <SelectItem value="offline">Offline</SelectItem>
                            </SelectContent>
                          </Select>
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            {/* Amenities */}
            <Card>
              <CardHeader><CardTitle>Amenities</CardTitle></CardHeader>
              <CardContent>
                <div className="flex flex-wrap gap-3">
                  {amenitiesList.map((amenity) => (
                    <label key={amenity} className="flex items-center gap-2 px-3 py-2 bg-slate-50 rounded-lg cursor-pointer hover:bg-slate-100">
                      <Checkbox
                        checked={formData.amenities?.includes(amenity)}
                        onCheckedChange={(checked) => {
                          if (checked) {
                            setFormData({ ...formData, amenities: [...(formData.amenities || []), amenity] });
                          } else {
                            setFormData({ ...formData, amenities: formData.amenities?.filter(a => a !== amenity) || [] });
                          }
                        }}
                      />
                      <span className="text-sm">{amenity}</span>
                    </label>
                  ))}
                </div>
              </CardContent>
            </Card>

            {/* Payment Methods */}
            <Card>
              <CardHeader><CardTitle>Payment Methods</CardTitle></CardHeader>
              <CardContent>
                <div className="flex flex-wrap gap-3">
                  {paymentMethods.map((method) => (
                    <label key={method} className="flex items-center gap-2 px-3 py-2 bg-slate-50 rounded-lg cursor-pointer hover:bg-slate-100">
                      <Checkbox
                        checked={formData.payment_methods?.includes(method)}
                        onCheckedChange={(checked) => {
                          if (checked) {
                            setFormData({ ...formData, payment_methods: [...(formData.payment_methods || []), method] });
                          } else {
                            setFormData({ ...formData, payment_methods: formData.payment_methods?.filter(m => m !== method) || [] });
                          }
                        }}
                      />
                      <span className="text-sm capitalize">{method.replace('_', ' ')}</span>
                    </label>
                  ))}
                </div>
              </CardContent>
            </Card>
          </form>
        </main>
      </div>
    </div>
  );
};

export default StationEdit;
