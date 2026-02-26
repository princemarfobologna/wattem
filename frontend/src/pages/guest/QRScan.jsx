import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { apiClient } from '@/App';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { toast } from 'sonner';
import { Zap, QrCode, CreditCard, AlertCircle } from 'lucide-react';

const QRScan = () => {
  const { token } = useParams();
  const [qrData, setQrData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [email, setEmail] = useState('');
  const [processing, setProcessing] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    validateQRCode();
  }, [token]);

  const validateQRCode = async () => {
    try {
      const response = await apiClient.get(`/qr/scan/${token}`);
      setQrData(response.data);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Invalid or expired QR code');
    } finally {
      setLoading(false);
    }
  };

  const handleStartGuestSession = async () => {
    if (!email) {
      toast.error('Please enter your email');
      return;
    }
    
    setProcessing(true);
    try {
      const response = await apiClient.post('/qr/start-guest-session', null, {
        params: {
          qr_token: token,
          email: email,
          payment_method: 'stripe'
        }
      });

      // Redirect to payment
      const paymentRes = await apiClient.post('/payments/stripe/create-session', null, {
        params: {
          session_id: response.data.session_id,
          amount: 50 // Pre-auth amount
        }
      });

      window.location.href = paymentRes.data.checkout_url;
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to start session');
    } finally {
      setProcessing(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-indigo-600 to-violet-700 flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-white"></div>
      </div>
    );
  }

  if (!qrData?.valid) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
        <Card className="max-w-md w-full">
          <CardContent className="pt-6 text-center">
            <AlertCircle className="w-16 h-16 mx-auto text-red-500 mb-4" />
            <h2 className="text-xl font-bold mb-2">Invalid QR Code</h2>
            <p className="text-slate-500 mb-6">This QR code is invalid or has expired.</p>
            <Button onClick={() => navigate('/')} className="w-full">
              Go to Homepage
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  const station = qrData.station;
  const connector = qrData.connector;

  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-600 to-violet-700 flex items-center justify-center p-4">
      <Card className="max-w-md w-full">
        <CardHeader className="text-center">
          <div className="w-16 h-16 mx-auto rounded-2xl bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center mb-4">
            <Zap className="w-8 h-8 text-white" />
          </div>
          <CardTitle className="text-2xl">Guest Charging</CardTitle>
          <CardDescription>Scan & Charge without an account</CardDescription>
        </CardHeader>
        
        <CardContent className="space-y-6">
          {/* Station Info */}
          <div className="p-4 bg-slate-50 rounded-xl">
            <h3 className="font-semibold mb-2">{station?.name}</h3>
            <div className="flex items-center justify-between text-sm">
              <span className="text-slate-500">{connector?.connector_type}</span>
              <span className="font-medium">{connector?.power_kw} kW</span>
            </div>
            <div className="flex items-center justify-between text-sm mt-1">
              <span className="text-slate-500">Price</span>
              <span className="font-semibold text-emerald-600">{connector?.price_per_kwh} MAD/kWh</span>
            </div>
          </div>

          {/* Email Input */}
          <div className="space-y-2">
            <Label htmlFor="email">Your Email (for receipt)</Label>
            <Input
              id="email"
              type="email"
              placeholder="your@email.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              data-testid="guest-email-input"
            />
          </div>

          {/* Payment Notice */}
          <div className="flex items-start gap-3 p-3 bg-amber-50 rounded-lg text-sm">
            <CreditCard className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
            <p className="text-amber-800">
              A pre-authorization of <strong>50 MAD</strong> will be held on your card. You'll only be charged for the actual energy used.
            </p>
          </div>

          {/* Start Button */}
          <Button 
            className="w-full h-12 bg-indigo-600 hover:bg-indigo-700 text-lg font-semibold"
            onClick={handleStartGuestSession}
            disabled={processing}
            data-testid="start-guest-charging-btn"
          >
            {processing ? 'Processing...' : 'Start Charging'}
          </Button>

          <p className="text-center text-sm text-slate-500">
            Want to save your sessions?{' '}
            <a href="/register" className="text-indigo-600 font-medium">Create an account</a>
          </p>
        </CardContent>
      </Card>
    </div>
  );
};

export default QRScan;
