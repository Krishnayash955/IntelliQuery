import React, { useState, useCallback } from 'react';
import { BrowserRouter, Routes, Route, Navigate, useNavigate, useLocation } from 'react-router-dom';
import {
  Box,
  AppBar,
  Toolbar,
  Typography,
  IconButton,
  Avatar,
  Menu,
  MenuItem,
  Tabs,
  Tab,
  CssBaseline,
  ThemeProvider,
  createTheme,
} from '@mui/material';
import {
  Menu as MenuIcon,
  Storage as SQLIcon,
  CloudQueue as MongoIcon,
  AccountCircle,
  Logout as LogoutIcon,
  Cable as ConnectionIcon,
} from '@mui/icons-material';

import { AuthProvider, useAuth } from './contexts/AuthContext';
import ChatSidebar from './components/ChatSidebar';
import Login from './pages/Login';
import Register from './pages/Register';
import SQLQueryPage from './pages/SQLQueryPage';
import MongoQueryPage from './pages/MongoQueryPage';
import ConnectionsPage from './pages/ConnectionsPage';
import { ChatSession } from './services/api';

const theme = createTheme({
  palette: {
    mode: 'light',
    primary: {
      main: '#1976d2',
    },
    secondary: {
      main: '#dc004e',
    },
    success: {
      main: '#4caf50',
    },
  },
});

// Protected Route component
const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh' }}>
        <Typography>Loading...</Typography>
      </Box>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return <>{children}</>;
};

// Main Dashboard component
const Dashboard: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { user, logout } = useAuth();
  
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [currentSession, setCurrentSession] = useState<ChatSession | null>(null);
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);

  // Determine current tab from location
  const getCurrentTab = () => {
    if (location.pathname === '/mongodb') return 1;
    if (location.pathname === '/connections') return 2;
    return 0; // SQL
  };
  const currentTab = getCurrentTab();

  const handleTabChange = (_event: React.SyntheticEvent, newValue: number) => {
    if (newValue === 0) {
      navigate('/sql');
    } else if (newValue === 1) {
      navigate('/mongodb');
    } else if (newValue === 2) {
      navigate('/connections');
    }
  };

  const handleMenuOpen = (event: React.MouseEvent<HTMLElement>) => {
    setAnchorEl(event.currentTarget);
  };

  const handleMenuClose = () => {
    setAnchorEl(null);
  };

  const handleLogout = async () => {
    handleMenuClose();
    await logout();
    navigate('/login');
  };

  const handleSessionSelect = (session: ChatSession | null) => {
    setCurrentSession(session);
    if (session) {
      if (session.db_type === 'mongodb') {
        navigate('/mongodb');
      } else {
        navigate('/sql');
      }
    }
  };

  const handleNewMessage = useCallback(() => {
    // Refresh sidebar when new message is added
  }, []);

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100vh' }}>
      {/* App Bar */}
      <AppBar position="fixed" sx={{ zIndex: (theme) => theme.zIndex.drawer + 1 }}>
        <Toolbar>
          <IconButton
            color="inherit"
            edge="start"
            onClick={() => setSidebarOpen(!sidebarOpen)}
            sx={{ mr: 2 }}
          >
            <MenuIcon />
          </IconButton>
          <Typography variant="h6" component="div" sx={{ flexGrow: 0, mr: 4 }}>
            IntelliQuery
          </Typography>
          
          {/* Navigation Tabs */}
          <Tabs
            value={currentTab}
            onChange={handleTabChange}
            textColor="inherit"
            indicatorColor="secondary"
            sx={{ flexGrow: 1 }}
          >
            <Tab icon={<SQLIcon />} label="SQL" iconPosition="start" />
            <Tab icon={<MongoIcon />} label="MongoDB" iconPosition="start" />
            <Tab icon={<ConnectionIcon />} label="Connections" iconPosition="start" />
          </Tabs>

          {/* User Menu */}
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <Typography variant="body2">
              {user?.first_name || user?.username}
            </Typography>
            <IconButton color="inherit" onClick={handleMenuOpen}>
              <Avatar sx={{ width: 32, height: 32, bgcolor: 'secondary.main' }}>
                {(user?.first_name?.[0] || user?.username?.[0] || '?').toUpperCase()}
              </Avatar>
            </IconButton>
            <Menu
              anchorEl={anchorEl}
              open={Boolean(anchorEl)}
              onClose={handleMenuClose}
            >
              <MenuItem disabled>
                <AccountCircle sx={{ mr: 1 }} />
                {user?.email}
              </MenuItem>
              <MenuItem onClick={handleLogout}>
                <LogoutIcon sx={{ mr: 1 }} />
                Logout
              </MenuItem>
            </Menu>
          </Box>
        </Toolbar>
      </AppBar>

      {/* Main Content */}
      <Box sx={{ display: 'flex', flexGrow: 1, pt: '64px' }}>
        {/* Chat Sidebar */}
        <ChatSidebar
          open={sidebarOpen}
          currentSession={currentSession}
          onSessionSelect={handleSessionSelect}
          onRefresh={() => {}}
        />

        {/* Page Content */}
        <Box
          component="main"
          sx={{
            flexGrow: 1,
            p: 2,
            transition: (theme) =>
              theme.transitions.create('margin', {
                easing: theme.transitions.easing.easeOut,
                duration: theme.transitions.duration.enteringScreen,
              }),
            marginLeft: 0,
            height: 'calc(100vh - 64px)',
            overflow: 'hidden',
            boxSizing: 'border-box',
          }}
        >
          <Routes>
            <Route
              path="/"
              element={<Navigate to="/sql" replace />}
            />
            <Route
              path="/sql"
              element={
                <SQLQueryPage
                  currentSession={currentSession}
                  onNewMessage={handleNewMessage}
                />
              }
            />
            <Route
              path="/mongodb"
              element={
                <MongoQueryPage
                  currentSession={currentSession}
                  onNewMessage={handleNewMessage}
                />
              }
            />
            <Route
              path="/connections"
              element={<ConnectionsPage />}
            />
          </Routes>
        </Box>
      </Box>
    </Box>
  );
};

function App() {
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <BrowserRouter>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route
              path="/*"
              element={
                <ProtectedRoute>
                  <Dashboard />
                </ProtectedRoute>
              }
            />
          </Routes>
        </AuthProvider>
      </BrowserRouter>
    </ThemeProvider>
  );
}

export default App;
