import React, { useState, useEffect } from 'react';
import {
  Box,
  Paper,
  Typography,
  Button,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Alert,
  Chip,
  CircularProgress,
  Tooltip,
} from '@mui/material';
import {
  Add as AddIcon,
  Delete as DeleteIcon,
  Edit as EditIcon,
  CheckCircle as ConnectedIcon,
  Cancel as DisconnectedIcon,
  Refresh as TestIcon,
} from '@mui/icons-material';
import { api, DatabaseConnection } from '../services/api';

interface ConnectionFormData {
  name: string;
  db_type: 'postgresql' | 'mysql' | 'mongodb';
  host: string;
  port: string;
  database_name: string;
  username: string;
  password: string;
}

const initialFormData: ConnectionFormData = {
  name: '',
  db_type: 'postgresql',
  host: 'localhost',
  port: '',
  database_name: '',
  username: '',
  password: '',
};

const ConnectionsPage: React.FC = () => {
  const [connections, setConnections] = useState<DatabaseConnection[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [formData, setFormData] = useState<ConnectionFormData>(initialFormData);
  const [testResult, setTestResult] = useState<{ success: boolean; message: string } | null>(null);
  const [isTesting, setIsTesting] = useState(false);

  const loadConnections = async () => {
    setIsLoading(true);
    try {
      const data = await api.connections.list();
      setConnections(data);
    } catch (err) {
      console.error('Failed to load connections:', err);
      setError('Failed to load connections');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadConnections();
  }, []);

  const handleOpenDialog = (connection?: DatabaseConnection) => {
    if (connection) {
      setEditingId(connection.id);
      setFormData({
        name: connection.name,
        db_type: connection.db_type,
        host: connection.host,
        port: connection.port.toString(),
        database_name: connection.database_name,
        username: connection.username,
        password: '',
      });
    } else {
      setEditingId(null);
      setFormData(initialFormData);
    }
    setTestResult(null);
    setDialogOpen(true);
  };

  const handleCloseDialog = () => {
    setDialogOpen(false);
    setEditingId(null);
    setFormData(initialFormData);
    setTestResult(null);
  };

  const handleFormChange = (field: keyof ConnectionFormData, value: string) => {
    setFormData((prev) => ({ ...prev, [field]: value }));
    setTestResult(null);
  };

  const handleTestConnection = async () => {
    setIsTesting(true);
    setTestResult(null);
    try {
      const result = await api.connections.test({
        db_type: formData.db_type,
        host: formData.host,
        port: formData.port ? parseInt(formData.port) : undefined,
        database_name: formData.database_name,
        username: formData.username || undefined,
        password: formData.password || undefined,
      });
      setTestResult(result);
    } catch (err: unknown) {
      const error = err as { response?: { data?: { message?: string } } };
      setTestResult({
        success: false,
        message: error.response?.data?.message || 'Connection test failed',
      });
    } finally {
      setIsTesting(false);
    }
  };

  const handleSave = async () => {
    try {
      const payload = {
        name: formData.name,
        db_type: formData.db_type,
        host: formData.host,
        port: formData.port ? parseInt(formData.port) : undefined,
        database_name: formData.database_name,
        username: formData.username || undefined,
        password: formData.password || undefined,
      };

      if (editingId) {
        const updated = await api.connections.update(editingId, payload);
        setConnections((prev) =>
          prev.map((c) => (c.id === editingId ? updated : c))
        );
      } else {
        const created = await api.connections.create(payload);
        setConnections((prev) => [...prev, created]);
      }
      handleCloseDialog();
    } catch (err: unknown) {
      const error = err as { response?: { data?: Record<string, string[]> } };
      if (error.response?.data) {
        const errors = Object.entries(error.response.data)
          .map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(', ') : value}`)
          .join('; ');
        setError(errors);
      } else {
        setError('Failed to save connection');
      }
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm('Are you sure you want to delete this connection?')) return;
    
    try {
      await api.connections.delete(id);
      setConnections((prev) => prev.filter((c) => c.id !== id));
    } catch (err) {
      console.error('Failed to delete connection:', err);
      setError('Failed to delete connection');
    }
  };

  const getDefaultPort = (dbType: string): string => {
    switch (dbType) {
      case 'postgresql':
        return '5432';
      case 'mysql':
        return '3306';
      case 'mongodb':
        return '27017';
      default:
        return '';
    }
  };

  const getDbTypeColor = (dbType: string): 'primary' | 'success' | 'warning' => {
    switch (dbType) {
      case 'postgresql':
        return 'primary';
      case 'mysql':
        return 'warning';
      case 'mongodb':
        return 'success';
      default:
        return 'primary';
    }
  };

  return (
    <Box sx={{ p: 3 }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h5">Database Connections</Typography>
        <Button
          variant="contained"
          startIcon={<AddIcon />}
          onClick={() => handleOpenDialog()}
        >
          Add Connection
        </Button>
      </Box>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Name</TableCell>
              <TableCell>Type</TableCell>
              <TableCell>Host</TableCell>
              <TableCell>Database</TableCell>
              <TableCell>Status</TableCell>
              <TableCell>Last Used</TableCell>
              <TableCell align="right">Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {isLoading ? (
              <TableRow>
                <TableCell colSpan={7} align="center">
                  <CircularProgress size={24} />
                </TableCell>
              </TableRow>
            ) : connections.length === 0 ? (
              <TableRow>
                <TableCell colSpan={7} align="center">
                  No connections configured. Add one to get started.
                </TableCell>
              </TableRow>
            ) : (
              connections.map((conn) => (
                <TableRow key={conn.id}>
                  <TableCell>{conn.name}</TableCell>
                  <TableCell>
                    <Chip
                      label={conn.db_type.toUpperCase()}
                      size="small"
                      color={getDbTypeColor(conn.db_type)}
                    />
                  </TableCell>
                  <TableCell>{`${conn.host}:${conn.port}`}</TableCell>
                  <TableCell>{conn.database_name}</TableCell>
                  <TableCell>
                    {conn.is_active ? (
                      <Tooltip title="Active">
                        <ConnectedIcon color="success" />
                      </Tooltip>
                    ) : (
                      <Tooltip title="Inactive">
                        <DisconnectedIcon color="error" />
                      </Tooltip>
                    )}
                  </TableCell>
                  <TableCell>
                    {conn.last_used_at
                      ? new Date(conn.last_used_at).toLocaleString()
                      : 'Never'}
                  </TableCell>
                  <TableCell align="right">
                    <IconButton
                      size="small"
                      onClick={() => handleOpenDialog(conn)}
                    >
                      <EditIcon />
                    </IconButton>
                    <IconButton
                      size="small"
                      onClick={() => handleDelete(conn.id)}
                    >
                      <DeleteIcon />
                    </IconButton>
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </TableContainer>

      {/* Add/Edit Dialog */}
      <Dialog open={dialogOpen} onClose={handleCloseDialog} maxWidth="sm" fullWidth>
        <DialogTitle>
          {editingId ? 'Edit Connection' : 'Add Connection'}
        </DialogTitle>
        <DialogContent>
          <TextField
            fullWidth
            label="Connection Name"
            value={formData.name}
            onChange={(e) => handleFormChange('name', e.target.value)}
            margin="normal"
            required
          />
          <FormControl fullWidth margin="normal">
            <InputLabel>Database Type</InputLabel>
            <Select
              value={formData.db_type}
              onChange={(e) => {
                const newType = e.target.value as ConnectionFormData['db_type'];
                handleFormChange('db_type', newType);
                if (!formData.port) {
                  handleFormChange('port', getDefaultPort(newType));
                }
              }}
              label="Database Type"
            >
              <MenuItem value="postgresql">PostgreSQL</MenuItem>
              <MenuItem value="mysql">MySQL</MenuItem>
              <MenuItem value="mongodb">MongoDB</MenuItem>
            </Select>
          </FormControl>
          <TextField
            fullWidth
            label="Host"
            value={formData.host}
            onChange={(e) => handleFormChange('host', e.target.value)}
            margin="normal"
            required
          />
          <TextField
            fullWidth
            label="Port"
            value={formData.port}
            onChange={(e) => handleFormChange('port', e.target.value)}
            margin="normal"
            placeholder={getDefaultPort(formData.db_type)}
          />
          <TextField
            fullWidth
            label="Database Name"
            value={formData.database_name}
            onChange={(e) => handleFormChange('database_name', e.target.value)}
            margin="normal"
            required
          />
          <TextField
            fullWidth
            label="Username"
            value={formData.username}
            onChange={(e) => handleFormChange('username', e.target.value)}
            margin="normal"
          />
          <TextField
            fullWidth
            label="Password"
            type="password"
            value={formData.password}
            onChange={(e) => handleFormChange('password', e.target.value)}
            margin="normal"
            helperText={editingId ? 'Leave blank to keep existing password' : ''}
          />

          {testResult && (
            <Alert
              severity={testResult.success ? 'success' : 'error'}
              sx={{ mt: 2 }}
            >
              {testResult.message}
            </Alert>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={handleCloseDialog}>Cancel</Button>
          <Button
            onClick={handleTestConnection}
            disabled={isTesting || !formData.host || !formData.database_name}
            startIcon={isTesting ? <CircularProgress size={16} /> : <TestIcon />}
          >
            Test Connection
          </Button>
          <Button
            onClick={handleSave}
            variant="contained"
            disabled={!formData.name || !formData.host || !formData.database_name}
          >
            Save
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default ConnectionsPage;
