import React, { useState, useEffect } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { apiClient, useAuth } from '@/App';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Badge } from '@/components/ui/badge';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { Textarea } from '@/components/ui/textarea';
import { 
  LayoutDashboard, MapPin, Zap, Users, Settings, LogOut,
  Activity, Save, Bell, CreditCard, Globe, Shield, Server, Calendar,
  Menu, X, Webhook, Link2, Database, Code, Key
} from 'lucide-react';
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

const SettingsPage = () => {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  
  // General Settings
  const [generalSettings, setGeneralSettings] = useState({
    platformName: 'WATTSC',
    defaultCurrency: 'MAD',
    defaultVatRate: 20,
    supportEmail: 'support@wattsc.ma',
    supportPhone: '+212 600 000 000'
  });

  // Pricing Settings
  const [pricingSettings, setPricingSettings] = useState({
    defaultPricePerKwh: 2.5,
    peakHourMultiplier: 1.5,
    peakHoursStart: '18:00',
    peakHoursEnd: '22:00',
    dynamicPricingEnabled: false
  });

  // Notification Settings
  const [notificationSettings, setNotificationSettings] = useState({
    emailNotifications: true,
    smsNotifications: false,
    pushNotifications: true,
    sessionStartAlert: true,
    sessionEndAlert: true,
    lowBalanceAlert: true
  });

  // Integration Settings
  const [integrationSettings, setIntegrationSettings] = useState({
    stripeEnabled: true,
    stripePublicKey: 'pk_test_***',
    cmiEnabled: false,
    cmiMerchantId: '',
    ocppEnabled: true,
    ocppServerUrl: 'wss://ocpp.wattsc.ma',
    citrineOsUrl: 'http://citrineos:8080'
  });

  // Webhook Settings
  const [webhooks, setWebhooks] = useState([
    { id: 1, name: 'Session Events', url: 'https://api.example.com/webhook/session', events: ['session.started', 'session.ended'], active: true },
    { id: 2, name: 'Payment Events', url: 'https://api.example.com/webhook/payment', events: ['payment.success', 'payment.failed'], active: true }
  ]);

  const handleSave = async (section) => {
    setSaving(true);
    try {
      // In production, this would call the API
      await new Promise(resolve => setTimeout(resolve, 500));
      toast.success(`${section} saved successfully`);
    } catch (error) {
      toast.error('Failed to save settings');
    } finally {
      setSaving(false);
    }
  };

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
              <h1 className="text-xl font-heading font-bold">Platform Settings</h1>
            </div>
          </div>
        </header>

        <main className="p-4 lg:p-8">
          <Tabs defaultValue="general" className="space-y-6">
            <TabsList className="bg-white border">
              <TabsTrigger value="general" className="gap-2"><Globe className="w-4 h-4" />General</TabsTrigger>
              <TabsTrigger value="pricing" className="gap-2"><CreditCard className="w-4 h-4" />Pricing</TabsTrigger>
              <TabsTrigger value="notifications" className="gap-2"><Bell className="w-4 h-4" />Notifications</TabsTrigger>
              <TabsTrigger value="integrations" className="gap-2"><Link2 className="w-4 h-4" />Integrations</TabsTrigger>
              <TabsTrigger value="ocpp" className="gap-2"><Server className="w-4 h-4" />OCPP / CitrineOS</TabsTrigger>
              <TabsTrigger value="webhooks" className="gap-2"><Webhook className="w-4 h-4" />Webhooks</TabsTrigger>
            </TabsList>

            {/* General Settings */}
            <TabsContent value="general">
              <Card>
                <CardHeader>
                  <CardTitle>General Settings</CardTitle>
                  <CardDescription>Configure basic platform settings</CardDescription>
                </CardHeader>
                <CardContent className="space-y-6">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div className="space-y-2">
                      <Label>Platform Name</Label>
                      <Input value={generalSettings.platformName} onChange={(e) => setGeneralSettings({...generalSettings, platformName: e.target.value})} />
                    </div>
                    <div className="space-y-2">
                      <Label>Default Currency</Label>
                      <Input value={generalSettings.defaultCurrency} onChange={(e) => setGeneralSettings({...generalSettings, defaultCurrency: e.target.value})} />
                    </div>
                    <div className="space-y-2">
                      <Label>VAT Rate (%)</Label>
                      <Input type="number" value={generalSettings.defaultVatRate} onChange={(e) => setGeneralSettings({...generalSettings, defaultVatRate: parseFloat(e.target.value)})} />
                    </div>
                    <div className="space-y-2">
                      <Label>Support Email</Label>
                      <Input type="email" value={generalSettings.supportEmail} onChange={(e) => setGeneralSettings({...generalSettings, supportEmail: e.target.value})} />
                    </div>
                    <div className="space-y-2">
                      <Label>Support Phone</Label>
                      <Input value={generalSettings.supportPhone} onChange={(e) => setGeneralSettings({...generalSettings, supportPhone: e.target.value})} />
                    </div>
                  </div>
                  <Button className="bg-indigo-600 hover:bg-indigo-700" onClick={() => handleSave('General settings')} disabled={saving}>
                    <Save className="w-4 h-4 mr-2" />{saving ? 'Saving...' : 'Save Changes'}
                  </Button>
                </CardContent>
              </Card>
            </TabsContent>

            {/* Pricing Settings */}
            <TabsContent value="pricing">
              <Card>
                <CardHeader>
                  <CardTitle>Pricing Configuration</CardTitle>
                  <CardDescription>Set default pricing and dynamic pricing rules</CardDescription>
                </CardHeader>
                <CardContent className="space-y-6">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div className="space-y-2">
                      <Label>Default Price per kWh (MAD)</Label>
                      <Input type="number" step="0.1" value={pricingSettings.defaultPricePerKwh} onChange={(e) => setPricingSettings({...pricingSettings, defaultPricePerKwh: parseFloat(e.target.value)})} />
                    </div>
                    <div className="space-y-2">
                      <Label>Peak Hour Multiplier</Label>
                      <Input type="number" step="0.1" value={pricingSettings.peakHourMultiplier} onChange={(e) => setPricingSettings({...pricingSettings, peakHourMultiplier: parseFloat(e.target.value)})} />
                    </div>
                    <div className="space-y-2">
                      <Label>Peak Hours Start</Label>
                      <Input type="time" value={pricingSettings.peakHoursStart} onChange={(e) => setPricingSettings({...pricingSettings, peakHoursStart: e.target.value})} />
                    </div>
                    <div className="space-y-2">
                      <Label>Peak Hours End</Label>
                      <Input type="time" value={pricingSettings.peakHoursEnd} onChange={(e) => setPricingSettings({...pricingSettings, peakHoursEnd: e.target.value})} />
                    </div>
                  </div>
                  <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                    <div>
                      <p className="font-medium">Dynamic Pricing</p>
                      <p className="text-sm text-slate-500">Automatically adjust prices based on demand</p>
                    </div>
                    <Switch checked={pricingSettings.dynamicPricingEnabled} onCheckedChange={(v) => setPricingSettings({...pricingSettings, dynamicPricingEnabled: v})} />
                  </div>
                  <Button className="bg-indigo-600 hover:bg-indigo-700" onClick={() => handleSave('Pricing settings')} disabled={saving}>
                    <Save className="w-4 h-4 mr-2" />{saving ? 'Saving...' : 'Save Changes'}
                  </Button>
                </CardContent>
              </Card>
            </TabsContent>

            {/* Notifications */}
            <TabsContent value="notifications">
              <Card>
                <CardHeader>
                  <CardTitle>Notification Settings</CardTitle>
                  <CardDescription>Configure how users receive notifications</CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  {[
                    { key: 'emailNotifications', label: 'Email Notifications', desc: 'Send notifications via email' },
                    { key: 'smsNotifications', label: 'SMS Notifications', desc: 'Send notifications via SMS' },
                    { key: 'pushNotifications', label: 'Push Notifications', desc: 'Send push notifications to mobile app' },
                    { key: 'sessionStartAlert', label: 'Session Start Alert', desc: 'Notify when charging session starts' },
                    { key: 'sessionEndAlert', label: 'Session End Alert', desc: 'Notify when charging session ends' },
                    { key: 'lowBalanceAlert', label: 'Low Balance Alert', desc: 'Notify when account balance is low' }
                  ].map((item) => (
                    <div key={item.key} className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                      <div>
                        <p className="font-medium">{item.label}</p>
                        <p className="text-sm text-slate-500">{item.desc}</p>
                      </div>
                      <Switch 
                        checked={notificationSettings[item.key]} 
                        onCheckedChange={(v) => setNotificationSettings({...notificationSettings, [item.key]: v})} 
                      />
                    </div>
                  ))}
                  <Button className="bg-indigo-600 hover:bg-indigo-700" onClick={() => handleSave('Notification settings')} disabled={saving}>
                    <Save className="w-4 h-4 mr-2" />{saving ? 'Saving...' : 'Save Changes'}
                  </Button>
                </CardContent>
              </Card>
            </TabsContent>

            {/* Integrations */}
            <TabsContent value="integrations">
              <div className="space-y-6">
                {/* Stripe */}
                <Card>
                  <CardHeader>
                    <div className="flex items-center justify-between">
                      <div>
                        <CardTitle>Stripe Payment Gateway</CardTitle>
                        <CardDescription>Accept card payments worldwide</CardDescription>
                      </div>
                      <Badge className={integrationSettings.stripeEnabled ? 'bg-emerald-100 text-emerald-700' : 'bg-slate-100'}>
                        {integrationSettings.stripeEnabled ? 'Enabled' : 'Disabled'}
                      </Badge>
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="flex items-center justify-between">
                      <Label>Enable Stripe</Label>
                      <Switch checked={integrationSettings.stripeEnabled} onCheckedChange={(v) => setIntegrationSettings({...integrationSettings, stripeEnabled: v})} />
                    </div>
                    <div className="space-y-2">
                      <Label>Stripe Public Key</Label>
                      <Input value={integrationSettings.stripePublicKey} onChange={(e) => setIntegrationSettings({...integrationSettings, stripePublicKey: e.target.value})} placeholder="pk_test_..." />
                    </div>
                    <p className="text-sm text-slate-500">
                      <Key className="w-4 h-4 inline mr-1" />
                      Stripe Secret Key is stored securely in environment variables
                    </p>
                  </CardContent>
                </Card>

                {/* CMI */}
                <Card>
                  <CardHeader>
                    <div className="flex items-center justify-between">
                      <div>
                        <CardTitle>CMI Morocco</CardTitle>
                        <CardDescription>Local payment gateway for Morocco</CardDescription>
                      </div>
                      <Badge className={integrationSettings.cmiEnabled ? 'bg-emerald-100 text-emerald-700' : 'bg-slate-100'}>
                        {integrationSettings.cmiEnabled ? 'Enabled' : 'Disabled'}
                      </Badge>
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="flex items-center justify-between">
                      <Label>Enable CMI</Label>
                      <Switch checked={integrationSettings.cmiEnabled} onCheckedChange={(v) => setIntegrationSettings({...integrationSettings, cmiEnabled: v})} />
                    </div>
                    <div className="space-y-2">
                      <Label>CMI Merchant ID</Label>
                      <Input value={integrationSettings.cmiMerchantId} onChange={(e) => setIntegrationSettings({...integrationSettings, cmiMerchantId: e.target.value})} placeholder="Your CMI merchant ID" />
                    </div>
                  </CardContent>
                </Card>
              </div>
            </TabsContent>

            {/* OCPP / CitrineOS */}
            <TabsContent value="ocpp">
              <div className="space-y-6">
                <Card>
                  <CardHeader>
                    <div className="flex items-center justify-between">
                      <div>
                        <CardTitle>OCPP 2.0.1 Configuration</CardTitle>
                        <CardDescription>Open Charge Point Protocol settings for charger communication</CardDescription>
                      </div>
                      <Badge className="bg-emerald-100 text-emerald-700">
                        <Server className="w-3 h-3 mr-1" />Active
                      </Badge>
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-6">
                    <div className="p-4 bg-blue-50 rounded-lg border border-blue-100">
                      <h4 className="font-medium text-blue-900 mb-2">OCPP Architecture</h4>
                      <p className="text-sm text-blue-700 mb-3">
                        WATTSC uses CitrineOS as the OCPP 2.0.1 Charging Station Management System (CSMS). 
                        Chargers connect to CitrineOS via WebSocket, and this platform (Django/FastAPI) handles 
                        the business logic layer.
                      </p>
                      <code className="text-xs bg-blue-100 px-2 py-1 rounded">
                        Charger → CitrineOS (OCPP WS) → WATTSC API (Business Logic)
                      </code>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                      <div className="space-y-2">
                        <Label>OCPP WebSocket Server URL</Label>
                        <Input value={integrationSettings.ocppServerUrl} onChange={(e) => setIntegrationSettings({...integrationSettings, ocppServerUrl: e.target.value})} placeholder="wss://ocpp.wattsc.ma" />
                        <p className="text-xs text-slate-500">Chargers connect to this endpoint</p>
                      </div>
                      <div className="space-y-2">
                        <Label>CitrineOS API URL</Label>
                        <Input value={integrationSettings.citrineOsUrl} onChange={(e) => setIntegrationSettings({...integrationSettings, citrineOsUrl: e.target.value})} placeholder="http://citrineos:8080" />
                        <p className="text-xs text-slate-500">Internal CitrineOS service endpoint</p>
                      </div>
                    </div>

                    <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                      <div>
                        <p className="font-medium">OCPP Integration</p>
                        <p className="text-sm text-slate-500">Enable charger communication via OCPP 2.0.1</p>
                      </div>
                      <Switch checked={integrationSettings.ocppEnabled} onCheckedChange={(v) => setIntegrationSettings({...integrationSettings, ocppEnabled: v})} />
                    </div>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle>CitrineOS Integration Status</CardTitle>
                    <CardDescription>Monitor the connection to CitrineOS CSMS</CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-4">
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                        <div className="p-4 bg-emerald-50 rounded-lg text-center">
                          <p className="text-2xl font-bold text-emerald-600">6</p>
                          <p className="text-xs text-emerald-700">Connected Chargers</p>
                        </div>
                        <div className="p-4 bg-blue-50 rounded-lg text-center">
                          <p className="text-2xl font-bold text-blue-600">2</p>
                          <p className="text-xs text-blue-700">Active Sessions</p>
                        </div>
                        <div className="p-4 bg-amber-50 rounded-lg text-center">
                          <p className="text-2xl font-bold text-amber-600">1</p>
                          <p className="text-xs text-amber-700">Pending Auth</p>
                        </div>
                        <div className="p-4 bg-slate-50 rounded-lg text-center">
                          <p className="text-2xl font-bold text-slate-600">99.9%</p>
                          <p className="text-xs text-slate-700">Uptime</p>
                        </div>
                      </div>

                      <div className="p-4 border rounded-lg">
                        <h4 className="font-medium mb-2">Supported OCPP Messages</h4>
                        <div className="flex flex-wrap gap-2">
                          {['BootNotification', 'StatusNotification', 'Authorize', 'StartTransaction', 'StopTransaction', 'MeterValues', 'Heartbeat', 'RemoteStartTransaction', 'RemoteStopTransaction'].map(msg => (
                            <Badge key={msg} variant="outline" className="text-xs">{msg}</Badge>
                          ))}
                        </div>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </div>
            </TabsContent>

            {/* Webhooks */}
            <TabsContent value="webhooks">
              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <div>
                      <CardTitle>Webhook Configuration</CardTitle>
                      <CardDescription>Configure webhooks to receive real-time event notifications</CardDescription>
                    </div>
                    <Button variant="outline" size="sm">
                      <Webhook className="w-4 h-4 mr-2" />Add Webhook
                    </Button>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    {webhooks.map((webhook) => (
                      <div key={webhook.id} className="p-4 border rounded-lg">
                        <div className="flex items-center justify-between mb-3">
                          <div className="flex items-center gap-3">
                            <div className={`w-3 h-3 rounded-full ${webhook.active ? 'bg-emerald-500' : 'bg-slate-300'}`}></div>
                            <h4 className="font-medium">{webhook.name}</h4>
                          </div>
                          <Switch checked={webhook.active} />
                        </div>
                        <div className="space-y-2">
                          <p className="text-sm text-slate-600 font-mono bg-slate-50 p-2 rounded">{webhook.url}</p>
                          <div className="flex flex-wrap gap-1">
                            {webhook.events.map(event => (
                              <Badge key={event} variant="outline" className="text-xs">{event}</Badge>
                            ))}
                          </div>
                        </div>
                      </div>
                    ))}

                    <div className="p-4 bg-slate-50 rounded-lg">
                      <h4 className="font-medium mb-2">Available Event Types</h4>
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-sm">
                        <div><code className="text-xs bg-slate-200 px-1 rounded">session.started</code></div>
                        <div><code className="text-xs bg-slate-200 px-1 rounded">session.ended</code></div>
                        <div><code className="text-xs bg-slate-200 px-1 rounded">session.updated</code></div>
                        <div><code className="text-xs bg-slate-200 px-1 rounded">payment.success</code></div>
                        <div><code className="text-xs bg-slate-200 px-1 rounded">payment.failed</code></div>
                        <div><code className="text-xs bg-slate-200 px-1 rounded">charger.online</code></div>
                        <div><code className="text-xs bg-slate-200 px-1 rounded">charger.offline</code></div>
                        <div><code className="text-xs bg-slate-200 px-1 rounded">charger.fault</code></div>
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>
        </main>
      </div>
    </div>
  );
};

export default SettingsPage;
