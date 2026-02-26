import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { XCircle } from 'lucide-react';

const PaymentCancel = () => {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
      <Card className="max-w-md w-full">
        <CardContent className="pt-8 pb-6 text-center">
          <div className="w-20 h-20 mx-auto rounded-full bg-amber-100 flex items-center justify-center mb-4">
            <XCircle className="w-12 h-12 text-amber-600" />
          </div>
          <h2 className="text-xl font-bold mb-2">Payment Cancelled</h2>
          <p className="text-slate-600 mb-6">
            Your payment was cancelled. No charges have been made to your card.
          </p>
          <div className="space-y-3">
            <Button 
              className="w-full bg-indigo-600 hover:bg-indigo-700"
              onClick={() => navigate(-1)}
            >
              Try Again
            </Button>
            <Button 
              variant="outline"
              className="w-full"
              onClick={() => navigate('/app')}
            >
              Back to Home
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default PaymentCancel;
