import { useState } from "react";
import { useLocation } from "wouter";
import { Shield, Menu, X } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function LandingPage() {
  const [, setLocation] = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <div className="min-h-screen bg-gradient-to-b from-blue-50 to-white">
      {/* Header */}
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-4">
            <div className="flex items-center gap-2">
              <Shield className="h-8 w-8 text-blue-600" />
              <span className="text-2xl font-bold text-blue-900">EvacAssist</span>
            </div>

            {/* Desktop Navigation */}
            <nav className="hidden md:flex items-center gap-6">
              <Button variant="ghost" onClick={() => setMenuOpen(!menuOpen)}>
                Dashboard
              </Button>
              <Button variant="ghost" onClick={() => setMenuOpen(!menuOpen)}>
                Family Groups
              </Button>
              <Button variant="ghost" onClick={() => setMenuOpen(!menuOpen)}>
                Evacuation
              </Button>
              <Button variant="ghost" onClick={() => setMenuOpen(!menuOpen)}>
                Resources
              </Button>
            </nav>

            {/* Auth Buttons */}
            <div className="hidden md:flex items-center gap-3">
              <Button variant="outline" onClick={() => setLocation("/login")}>
                Login
              </Button>
              <Button onClick={() => setLocation("/register")}>
                Get Started
              </Button>
            </div>

            {/* Mobile Menu Button */}
            <button
              className="md:hidden p-2"
              onClick={() => setMenuOpen(!menuOpen)}
            >
              {menuOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
            </button>
          </div>

          {/* Mobile Menu */}
          {menuOpen && (
            <div className="md:hidden py-4 border-t">
              <div className="flex flex-col gap-3">
                <Button variant="ghost" className="justify-start">Dashboard</Button>
                <Button variant="ghost" className="justify-start">Family Groups</Button>
                <Button variant="ghost" className="justify-start">Evacuation</Button>
                <Button variant="ghost" className="justify-start">Resources</Button>
                <div className="pt-3 border-t flex flex-col gap-2">
                  <Button variant="outline" onClick={() => setLocation("/login")}>Login</Button>
                  <Button onClick={() => setLocation("/register")}>Get Started</Button>
                </div>
              </div>
            </div>
          )}
        </div>
      </header>

      {/* Hero Section */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="relative">
          {/* Background Image */}
          <div className="relative rounded-2xl overflow-hidden shadow-2xl">
            <div
              className="h-[500px] bg-cover bg-center relative"
              style={{
                backgroundImage: "linear-gradient(rgba(30, 64, 175, 0.7), rgba(30, 64, 175, 0.9)), url('https://images.unsplash.com/photo-1551882547-ff40c63fe5fa?w=1200')"
              }}
            >
              <div className="absolute inset-0 flex flex-col justify-center px-8 md:px-16 text-white">
                <h1 className="text-4xl md:text-6xl font-bold mb-6">
                  Keep Your Family Safe During Emergencies
                </h1>
                <p className="text-xl md:text-2xl mb-8 max-w-2xl">
                  Real-time coordination and communication when every second counts
                </p>
                <div>
                  <Button
                    size="lg"
                    className="bg-white text-blue-900 hover:bg-gray-100 text-lg px-8 py-6"
                    onClick={() => setLocation("/register")}
                  >
                    Get Started
                  </Button>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Features Section */}
        <div className="mt-20 grid md:grid-cols-3 gap-8">
          <div className="bg-white p-8 rounded-xl shadow-lg">
            <div className="h-12 w-12 bg-blue-100 rounded-lg flex items-center justify-center mb-4">
              <Shield className="h-6 w-6 text-blue-600" />
            </div>
            <h3 className="text-xl font-bold mb-3">Real-Time Alerts</h3>
            <p className="text-gray-600">
              Get instant weather alerts and emergency notifications to stay informed and prepared.
            </p>
          </div>

          <div className="bg-white p-8 rounded-xl shadow-lg">
            <div className="h-12 w-12 bg-blue-100 rounded-lg flex items-center justify-center mb-4">
              <Shield className="h-6 w-6 text-blue-600" />
            </div>
            <h3 className="text-xl font-bold mb-3">Family Tracking</h3>
            <p className="text-gray-600">
              Track family members in real-time and coordinate evacuation plans together.
            </p>
          </div>

          <div className="bg-white p-8 rounded-xl shadow-lg">
            <div className="h-12 w-12 bg-blue-100 rounded-lg flex items-center justify-center mb-4">
              <Shield className="h-6 w-6 text-blue-600" />
            </div>
            <h3 className="text-xl font-bold mb-3">Smart Routes</h3>
            <p className="text-gray-600">
              AI-powered evacuation route planning that adapts to current conditions.
            </p>
          </div>
        </div>

        {/* CTA Section */}
        <div className="mt-20 bg-blue-600 rounded-2xl shadow-xl p-12 text-center text-white">
          <h2 className="text-3xl font-bold mb-4">Ready to protect your family?</h2>
          <p className="text-xl mb-8">Join thousands of families using EvacAssist for emergency preparedness</p>
          <Button
            size="lg"
            className="bg-white text-blue-900 hover:bg-gray-100"
            onClick={() => setLocation("/register")}
          >
            Create Your Free Account
          </Button>
        </div>
      </main>

      {/* Footer */}
      <footer className="bg-gray-900 text-white mt-20 py-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <div className="flex items-center justify-center gap-2 mb-4">
            <Shield className="h-6 w-6" />
            <span className="text-xl font-bold">EvacAssist</span>
          </div>
          <p className="text-gray-400">
            © 2024 SafeEscape. Keeping families safe during emergencies.
          </p>
        </div>
      </footer>
    </div>
  );
}
