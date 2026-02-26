import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { apiClient } from '@/App';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { toast } from 'sonner';
import { CreditCard, Lock, CheckCircle, XCircle, Loader2 } from 'lucide-react';

const CMIDemoCheckout = () => {
  const { reference } = useParams();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [paymentInfo, setPaymentInfo] = useState(null);
  const [cardNumber, setCardNumber] = useState('');
  const [expiry, setExpiry] = useState('');
  const [cvv, setCvv] = useState('');

  useEffect(() => {
    // In a real scenario, you'd fetch payment info from the backend
    setPaymentInfo({
      reference: reference,
      amount: 50.00,
      currency: 'MAD'
    });
  }, [reference]);

  const formatCardNumber = (value) => {
    const v = value.replace(/\s+/g, '').replace(/[^0-9]/gi, '');
    const matches = v.match(/\d{4,16}/g);
    const match = (matches && matches[0]) || '';
    const parts = [];
    for (let i = 0, len = match.length; i < len; i += 4) {
      parts.push(match.substring(i, i + 4));
    }
    return parts.length ? parts.join(' ') : value;
  };

  const formatExpiry = (value) => {
    const v = value.replace(/\s+/g, '').replace(/[^0-9]/gi, '');
    if (v.length >= 2) {
      return v.substring(0, 2) + '/' + v.substring(2, 4);
    }
    return v;
  };

  const handleSubmit = async (success = true) => {
    setLoading(true);
    try {
      await apiClient.post(`/payments/cmi/demo-complete/${reference}?success=${success}`);
      
      if (success) {
        toast.success('Payment successful!');
        navigate('/payment/success');
      } else {
        toast.error('Payment declined');
        navigate('/payment/cancel');
      }
    } catch (error) {
      toast.error('Payment processing failed');
    } finally {
      setLoading(false);
    }
  };

  if (!paymentInfo) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-900">
        <Loader2 className="w-8 h-8 animate-spin text-violet-500" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 flex items-center justify-center p-4">
      <Card className="w-full max-w-md bg-slate-800 border-slate-700" data-testid="cmi-checkout-card">
        <CardHeader className="text-center">
          <div className="mx-auto w-16 h-16 bg-violet-600/20 rounded-full flex items-center justify-center mb-4">
            <CreditCard className="w-8 h-8 text-violet-400" />
          </div>
          <CardTitle className="text-white text-2xl">CMI Payment</CardTitle>
          <CardDescription className="text-slate-400">
            Demo Mode - Morocco Payment Gateway
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* Amount Display */}
          <div className="bg-slate-700/50 rounded-lg p-4 text-center">
            <p className="text-sm text-slate-400 mb-1">Amount to Pay</p>
            <p className="text-3xl font-bold text-white">
              {paymentInfo.amount.toFixed(2)} <span className="text-lg text-slate-400">MAD</span>
            </p>
            <p className="text-xs text-slate-500 mt-1">Reference: {reference}</p>
          </div>

          {/* Card Form (Demo) */}
          <div className="space-y-4">
            <div>
              <Label className="text-slate-300 mb-2 block">Card Number</Label>
              <Input
                placeholder="4111 1111 1111 1111"
                value={cardNumber}
                onChange={(e) => setCardNumber(formatCardNumber(e.target.value))}
                maxLength={19}
                className="bg-slate-700 border-slate-600 text-white"
                data-testid="card-number-input"
              />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label className="text-slate-300 mb-2 block">Expiry</Label>
                <Input
                  placeholder="MM/YY"
                  value={expiry}
                  onChange={(e) => setExpiry(formatExpiry(e.target.value))}
                  maxLength={5}
                  className="bg-slate-700 border-slate-600 text-white"
                  data-testid="expiry-input"
                />
              </div>
              <div>
                <Label className="text-slate-300 mb-2 block">CVV</Label>
                <Input
                  placeholder="123"
                  type="password"
                  value={cvv}
                  onChange={(e) => setCvv(e.target.value.replace(/\D/g, '').slice(0, 3))}
                  maxLength={3}
                  className="bg-slate-700 border-slate-600 text-white"
                  data-testid="cvv-input"
                />
              </div>
            </div>
          </div>

          {/* Demo Notice */}
          <div className="bg-yellow-500/10 border border-yellow-500/30 rounded-lg p-3">
            <p className="text-yellow-400 text-sm text-center">
              Demo Mode: Click buttons below to simulate payment result
            </p>
          </div>

          {/* Action Buttons */}
          <div className="space-y-3">
            <Button
              className="w-full bg-green-600 hover:bg-green-700 text-white"
              onClick={() => handleSubmit(true)}
              disabled={loading}
              data-testid="simulate-success-btn"
            >
              {loading ? (
                <Loader2 className="w-4 h-4 animate-spin mr-2" />
              ) : (
                <CheckCircle className="w-4 h-4 mr-2" />
              )}
              Simulate Successful Payment
            </Button>
            <Button
              variant="outline"
              className="w-full border-red-600 text-red-400 hover:bg-red-600/20"
              onClick={() => handleSubmit(false)}
              disabled={loading}
              data-testid="simulate-fail-btn"
            >
              <XCircle className="w-4 h-4 mr-2" />
              Simulate Failed Payment
            </Button>
          </div>

          {/* Security Notice */}
          <div className="flex items-center justify-center gap-2 text-slate-500 text-xs">
            <Lock className="w-3 h-3" />
            <span>Secure CMI Gateway Simulation</span>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default CMIDemoCheckout;
