import { Route, Switch, Redirect } from "wouter";
import { AuthProvider, useAuth } from "./contexts/AuthContext";
import { WebSocketProvider } from "./contexts/WebSocketContext";
import { Toaster } from "./components/ui/toaster";

// Pages
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import DashboardPage from "./pages/DashboardPage";
import FamilyGroupsPage from "./pages/FamilyGroupsPage";
import EvacuationPage from "./pages/EvacuationPage";
import ResourcesPage from "./pages/ResourcesPage";
import LandingPage from "./pages/LandingPage";

function ProtectedRoute({ component: Component }: { component: React.ComponentType }) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-lg">Loading...</div>
      </div>
    );
  }

  if (!user) {
    return <Redirect to="/landing" />;
  }

  return <Component />;
}

function PublicRoute({ component: Component }: { component: React.ComponentType }) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-lg">Loading...</div>
      </div>
    );
  }

  if (user) {
    return <Redirect to="/dashboard" />;
  }

  return <Component />;
}

function AppRoutes() {
  return (
    <Switch>
      <Route path="/landing" component={() => <PublicRoute component={LandingPage} />} />
      <Route path="/login" component={() => <PublicRoute component={LoginPage} />} />
      <Route path="/register" component={() => <PublicRoute component={RegisterPage} />} />
      <Route path="/dashboard" component={() => <ProtectedRoute component={DashboardPage} />} />
      <Route path="/family" component={() => <ProtectedRoute component={FamilyGroupsPage} />} />
      <Route path="/evacuation" component={() => <ProtectedRoute component={EvacuationPage} />} />
      <Route path="/resources" component={() => <ProtectedRoute component={ResourcesPage} />} />
      <Route path="/">
        {() => {
          const { user, loading } = useAuth();
          if (loading) return <div className="flex items-center justify-center min-h-screen">Loading...</div>;
          return user ? <Redirect to="/dashboard" /> : <Redirect to="/landing" />;
        }}
      </Route>
    </Switch>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <WebSocketProvider>
        <AppRoutes />
        <Toaster />
      </WebSocketProvider>
    </AuthProvider>
  );
}
