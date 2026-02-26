import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { apiClient, useAuth } from '@/App';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent } from '@/components/ui/card';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '@/components/ui/dialog';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { toast } from 'sonner';
import { 
  MapPin, Zap, Clock, ChevronLeft, Navigation, Phone, 
  Wifi, Coffee, Car, Shield, Umbrella, Accessibility, ShoppingCart, Toilet,
  CreditCard, Wallet, QrCode, Calendar, Battery
} from 'lucide-react';

const StationDetail = () => {
  const { stationId } = useParams();
  const [station, setStation] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedConnector, setSelectedConnector] = useState(null);
  const [showPaymentDialog, setShowPaymentDialog] = useState(false);
  const [selectedPayment, setSelectedPayment] = useState('stripe');
  const [startingSession, setStartingSession] = useState(false);
  const { user } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    fetchStation();
  }, [stationId]);

  const fetchStation = async () => {
    try {
      const response = await apiClient.get(`/stations/${stationId}`);
      setStation(response.data);
    } catch (error) {
      toast.error('Failed to load station details');
      navigate('/app');
    } finally {
      setLoading(false);
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'available': return 'bg-emerald-500';
      case 'charging': return 'bg-blue-500 animate-pulse';
      case 'busy': return 'bg-amber-500';
      case 'offline': return 'bg-red-500';
      default: return 'bg-slate-400';
    }
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'available': return 'bg-emerald-100 text-emerald-700 border-emerald-200';
      case 'charging': return 'bg-blue-100 text-blue-700 border-blue-200';
      case 'busy': return 'bg-amber-100 text-amber-700 border-amber-200';
      case 'offline': return 'bg-red-100 text-red-700 border-red-200';
      default: return 'bg-slate-100 text-slate-700 border-slate-200';
    }
  };

  const getConnectorIcon = (type) => {
    const icons = {
      'CCS2': '⚡',
      'Type2': '🔌',
      'CHAdeMO': '🔋',
      'Type1': '🔗',
      'Tesla': '🚗'
    };
    return icons[type] || '⚡';
  };

  const getAmenityIcon = (amenity) => {
    const icons = {
      'WiFi': <Wifi className="w-4 h-4" />,
      'Restaurant': <ShoppingCart className="w-4 h-4" />,
      'Coffee': <Coffee className="w-4 h-4" />,
      'Parking': <Car className="w-4 h-4" />,
      'Restroom': <Toilet className="w-4 h-4" />,
      '24/7': <Clock className="w-4 h-4" />,
      'Security': <Shield className="w-4 h-4" />,
      'Shelter': <Umbrella className="w-4 h-4" />,
      'Accessible': <Accessibility className="w-4 h-4" />
    };
    return icons[amenity] || <Zap className="w-4 h-4" />;
  };

  const handleStartCharging = (connector) => {
    if (connector.status !== 'available') {
      toast.error('This connector is not available');
      return;
    }
    setSelectedConnector(connector);
    setShowPaymentDialog(true);
  };

  const handleConfirmCharging = async () => {
    setStartingSession(true);
    try {
      // Start charging session
      const response = await apiClient.post('/sessions/start', {
        station_id: stationId,
        connector_id: selectedConnector.id,
        payment_method: selectedPayment
      });

      if (selectedPayment === 'stripe') {
        // Redirect to Stripe payment
        const paymentResponse = await apiClient.post('/payments/stripe/create-session', null, {
          params: {
            session_id: response.data.id,
            amount: 50 // Pre-auth amount
          }
        });
        window.location.href = paymentResponse.data.checkout_url;
      } else if (selectedPayment === 'subscription') {
        // Direct start for subscribers
        toast.success('Charging session started!');
        navigate(`/app/charging/${response.data.id}`);
      } else {
        toast.success('Session created. Please complete payment.');
        navigate(`/app/charging/${response.data.id}`);
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to start charging');
    } finally {
      setStartingSession(false);
      setShowPaymentDialog(false);
    }
  };

  const openInMaps = () => {
    if (station?.location) {
      const url = `https://www.google.com/maps/dir/?api=1&destination=${station.location.latitude},${station.location.longitude}`;
      window.open(url, '_blank');
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-indigo-600"></div>
      </div>
    );
  }

  if (!station) return null;

  return (
    <div className="min-h-screen bg-slate-50 pb-6">
      {/* Header Image */}
      <div className="relative h-56 bg-gradient-to-br from-indigo-600 to-violet-700">
        <button 
          onClick={() => navigate(-1)}
          className="absolute top-4 left-4 z-10 w-10 h-10 rounded-full bg-white/20 backdrop-blur flex items-center justify-center text-white"
        >
          <ChevronLeft className="w-6 h-6" />
        </button>
        
        {station.images?.[0] ? (
          <img src={station.images[0]} alt={station.name} className="w-full h-full object-cover" />
        ) : (
          <div className="w-full h-full flex items-center justify-center">
            <Zap className="w-24 h-24 text-white/30" />
          </div>
        )}
        
        <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black/60 to-transparent p-4">
          <h1 className="text-2xl font-heading font-bold text-white">{station.name}</h1>
          <p className="text-white/80 flex items-center gap-1 mt-1">
            <MapPin className="w-4 h-4" />
            {station.location?.address || station.location?.city}
          </p>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="px-4 -mt-6 relative z-10">
        <div className="bg-white rounded-2xl shadow-lg p-4 flex gap-3">
          <Button 
            className="flex-1 h-12 bg-indigo-600 hover:bg-indigo-700"
            onClick={openInMaps}
            data-testid="navigate-btn"
          >
            <Navigation className="w-5 h-5 mr-2" />
            Navigate
          </Button>
          <Button 
            variant="outline" 
            className="flex-1 h-12"
            onClick={() => navigate(`/app/reserve/${stationId}`)}
            data-testid="reserve-btn"
          >
            <Calendar className="w-5 h-5 mr-2" />
            Reserve
          </Button>
        </div>
      </div>

      {/* Station Info */}
      <div className="px-4 mt-6">
        <div className="flex items-center gap-4 mb-4">
          <div className="flex items-center gap-2 text-sm text-slate-600">
            <Clock className="w-4 h-4" />
            {station.opening_hours}
          </div>
          <Badge variant="outline" className="bg-emerald-50 text-emerald-700 border-emerald-200">
            {station.connectors?.filter(c => c.status === 'available').length} / {station.connectors?.length} available
          </Badge>
        </div>

        {station.description && (
          <p className="text-slate-600 text-sm mb-6">{station.description}</p>
        )}

        {/* Amenities */}
        <div className="mb-6">
          <h3 className="font-semibold text-slate-900 mb-3">Amenities</h3>
          <div className="flex flex-wrap gap-2">
            {station.amenities?.map((amenity, i) => (
              <div 
                key={i}
                className="flex items-center gap-1.5 px-3 py-1.5 bg-slate-100 rounded-full text-sm text-slate-700"
              >
                {getAmenityIcon(amenity)}
                {amenity}
              </div>
            ))}
          </div>
        </div>

        {/* Connectors */}
        <div>
          <h3 className="font-semibold text-slate-900 mb-3">Available Connectors</h3>
          <div className="space-y-3">
            {station.connectors?.map((connector) => (
              <Card 
                key={connector.id} 
                className={`cursor-pointer transition-all ${connector.status === 'available' ? 'hover:border-indigo-300' : 'opacity-60'}`}
                onClick={() => handleStartCharging(connector)}
                data-testid={`connector-${connector.id}`}
              >
                <CardContent className="p-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-4">
                      {/* Connector Icon */}
                      <div className={`w-12 h-12 rounded-xl flex items-center justify-center text-2xl ${
                        connector.connector_type === 'CCS2' ? 'bg-blue-100' :
                        connector.connector_type === 'Type2' ? 'bg-emerald-100' :
                        connector.connector_type === 'CHAdeMO' ? 'bg-amber-100' :
                        'bg-slate-100'
                      }`}>
                        {getConnectorIcon(connector.connector_type)}
                      </div>
                      
                      <div>
                        <div className="flex items-center gap-2">
                          <h4 className="font-semibold">{connector.connector_type}</h4>
                          <div className={`w-2 h-2 rounded-full ${getStatusColor(connector.status)}`}></div>
                        </div>
                        <p className="text-sm text-slate-500">{connector.power_kw} kW</p>
                      </div>
                    </div>

                    <div className="text-right">
                      <p className="font-bold text-emerald-600">{connector.price_per_kwh} MAD</p>
                      <p className="text-xs text-slate-500">per kWh</p>
                    </div>
                  </div>

                  {connector.status === 'available' && (
                    <Button 
                      className="w-full mt-3 bg-indigo-600 hover:bg-indigo-700"
                      data-testid={`start-charging-${connector.id}`}
                    >
                      <Battery className="w-4 h-4 mr-2" />
                      Start Charging
                    </Button>
                  )}

                  {connector.status !== 'available' && (
                    <Badge className={`mt-3 ${getStatusBadge(connector.status)}`}>
                      {connector.status.charAt(0).toUpperCase() + connector.status.slice(1)}
                    </Badge>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        </div>

        {/* Payment Methods */}
        <div className="mt-6">
          <h3 className="font-semibold text-slate-900 mb-3">Accepted Payment Methods</h3>
          <div className="flex flex-wrap gap-2">
            {station.payment_methods?.map((method, i) => (
              <Badge key={i} variant="outline" className="px-3 py-1">
                {method === 'stripe' && <CreditCard className="w-3 h-3 mr-1" />}
                {method === 'cmi' && <Wallet className="w-3 h-3 mr-1" />}
                {method === 'qr_pay' && <QrCode className="w-3 h-3 mr-1" />}
                {method.replace('_', ' ').toUpperCase()}
              </Badge>
            ))}
          </div>
        </div>
      </div>

      {/* Payment Dialog */}
      <Dialog open={showPaymentDialog} onOpenChange={setShowPaymentDialog}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Select Payment Method</DialogTitle>
          </DialogHeader>
          
          <div className="space-y-4 py-4">
            {selectedConnector && (
              <div className="p-4 bg-slate-50 rounded-xl">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="font-semibold">{selectedConnector.connector_type}</p>
                    <p className="text-sm text-slate-500">{selectedConnector.power_kw} kW</p>
                  </div>
                  <div className="text-right">
                    <p className="font-bold text-emerald-600">{selectedConnector.price_per_kwh} MAD/kWh</p>
                  </div>
                </div>
              </div>
            )}

            <div className="space-y-2">
              {user?.subscription_active && (
                <div 
                  className={`payment-method-card p-4 rounded-xl border-2 cursor-pointer ${selectedPayment === 'subscription' ? 'selected' : ''}`}
                  onClick={() => setSelectedPayment('subscription')}
                  data-testid="payment-subscription"
                >
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-full bg-violet-100 flex items-center justify-center">
                      <Zap className="w-5 h-5 text-violet-600" />
                    </div>
                    <div>
                      <p className="font-semibold">Subscription</p>
                      <p className="text-sm text-slate-500">Use your plan credits</p>
                    </div>
                  </div>
                </div>
              )}

              <div 
                className={`payment-method-card p-4 rounded-xl border-2 cursor-pointer ${selectedPayment === 'stripe' ? 'selected' : ''}`}
                onClick={() => setSelectedPayment('stripe')}
                data-testid="payment-stripe"
              >
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-full bg-indigo-100 flex items-center justify-center">
                    <CreditCard className="w-5 h-5 text-indigo-600" />
                  </div>
                  <div>
                    <p className="font-semibold">Card Payment</p>
                    <p className="text-sm text-slate-500">Pay with credit/debit card</p>
                  </div>
                </div>
              </div>

              <div 
                className={`payment-method-card p-4 rounded-xl border-2 cursor-pointer ${selectedPayment === 'cmi' ? 'selected' : ''}`}
                onClick={() => setSelectedPayment('cmi')}
                data-testid="payment-cmi"
              >
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-full bg-emerald-100 flex items-center justify-center">
                    <Wallet className="w-5 h-5 text-emerald-600" />
                  </div>
                  <div>
                    <p className="font-semibold">CMI</p>
                    <p className="text-sm text-slate-500">Morocco local payment</p>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setShowPaymentDialog(false)}>
              Cancel
            </Button>
            <Button 
              className="bg-indigo-600 hover:bg-indigo-700"
              onClick={handleConfirmCharging}
              disabled={startingSession}
              data-testid="confirm-payment-btn"
            >
              {startingSession ? 'Starting...' : 'Start Charging'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default StationDetail;
