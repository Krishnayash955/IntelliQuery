import React, { useState, useEffect, useRef } from 'react';
import {
  Box,
  Paper,
  Typography,
  TextField,
  Button,
  CircularProgress,
  Alert,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Divider,
  Card,
  CardContent,
  IconButton,
  Tooltip,
} from '@mui/material';
import {
  Send as SendIcon,
  ContentCopy as CopyIcon,
  Storage as StorageIcon,
} from '@mui/icons-material';
import { api, DatabaseConnection, QueryResponse, ChatSession, ChatMessage } from '../services/api';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism';
import ResultDisplay from '../components/ResultDisplay';

interface SQLQueryPageProps {
  currentSession: ChatSession | null;
  onNewMessage?: () => void;
}

const SQLQueryPage: React.FC<SQLQueryPageProps> = ({ currentSession, onNewMessage }) => {
  const [query, setQuery] = useState('');
  const [connections, setConnections] = useState<DatabaseConnection[]>([]);
  const [selectedConnection, setSelectedConnection] = useState<string>('');
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Load connections
  useEffect(() => {
    const loadConnections = async () => {
      try {
        const conns = await api.connections.list();
        const sqlConnections = conns.filter(
          (c) => c.db_type === 'postgresql' || c.db_type === 'mysql'
        );
        setConnections(sqlConnections);
      } catch (err) {
        console.error('Failed to load connections:', err);
      }
    };
    loadConnections();
  }, []);

  // Load messages when session changes
  useEffect(() => {
    const loadMessages = async () => {
      if (currentSession) {
        setActiveSessionId(currentSession.id);
        try {
          console.log('Loading messages for session:', currentSession.id);
          const msgs = await api.chat.getMessages(currentSession.id);
          console.log('Loaded messages:', msgs);
          setMessages(msgs);
        } catch (err) {
          console.error('Failed to load messages:', err);
          setMessages([]);
        }
      } else {
        setActiveSessionId(null);
        setMessages([]);
      }
    };
    loadMessages();
  }, [currentSession?.id]); // Use session ID for more reliable dependency

  // Scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;

    setIsLoading(true);
    setError(null);

    try {
      const response = await api.query.sql({
        query: query.trim(),
        session_id: activeSessionId || currentSession?.id || undefined,
        connection_id: selectedConnection || undefined,
      });

      // Update active session from response
      if (response.session_id) {
        setActiveSessionId(response.session_id);
      }

      // Add messages to local state for immediate feedback
      const userMessage: ChatMessage = {
        id: `temp-${Date.now()}`,
        role: 'user',
        content: query.trim(),
        generated_code: null,
        code_language: null,
        result_data: null,
        created_at: new Date().toISOString(),
      };

      const assistantMessage: ChatMessage = {
        id: `temp-${Date.now() + 1}`,
        role: 'assistant',
        content: response.analysis || 'Query processed successfully',
        generated_code: response.generated_sql || null,
        code_language: 'sql',
        result_data: response as Record<string, unknown>,
        created_at: new Date().toISOString(),
      };

      setMessages((prev) => [...prev, userMessage, assistantMessage]);
      setQuery('');
      onNewMessage?.();
    } catch (err: unknown) {
      const error = err as { response?: { data?: { error?: string } } };
      setError(error.response?.data?.error || 'Failed to process query');
    } finally {
      setIsLoading(false);
    }
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
  };

  const renderMessage = (message: ChatMessage) => {
    const isUser = message.role === 'user';
    const resultData = message.result_data as QueryResponse | null;

    return (
      <Box
        key={message.id}
        sx={{
          display: 'flex',
          justifyContent: isUser ? 'flex-end' : 'flex-start',
          mb: 2,
        }}
      >
        <Card
          sx={{
            maxWidth: isUser ? '80%' : '95%',
            bgcolor: isUser ? 'primary.main' : 'background.paper',
            color: isUser ? 'primary.contrastText' : 'text.primary',
          }}
        >
          <CardContent>
            {isUser ? (
              <Typography variant="body1" sx={{ whiteSpace: 'pre-wrap' }}>
                {message.content}
              </Typography>
            ) : (
              <>
                {resultData ? (
                  <ResultDisplay result={resultData} />
                ) : (
                  <Typography variant="body1" sx={{ whiteSpace: 'pre-wrap' }}>
                    {message.content}
                  </Typography>
                )}
                
                {resultData?.execution_time_ms && (
                  <Typography variant="caption" color="text.secondary" sx={{ mt: 2, display: 'block' }}>
                    Execution time: {resultData.execution_time_ms}ms
                  </Typography>
                )}
              </>
            )}
          </CardContent>
        </Card>
      </Box>
    );
  };

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column', gap: 2 }}>
      {/* Header */}
      <Paper sx={{ p: 2, flexShrink: 0 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, flexWrap: 'wrap' }}>
          <StorageIcon color="primary" />
          <Typography variant="h6">SQL Query Assistant</Typography>
          <Divider orientation="vertical" flexItem />
          <FormControl size="small" sx={{ minWidth: 200 }}>
            <InputLabel>Database Connection</InputLabel>
            <Select
              value={selectedConnection}
              onChange={(e) => setSelectedConnection(e.target.value)}
              label="Database Connection"
            >
              <MenuItem value="">
                <em>None (Schema Only)</em>
              </MenuItem>
              {connections.map((conn) => (
                <MenuItem key={conn.id} value={conn.id}>
                  {conn.name} ({conn.db_type})
                </MenuItem>
              ))}
            </Select>
          </FormControl>
        </Box>
      </Paper>

      {/* Messages */}
      <Paper sx={{ flexGrow: 1, overflow: 'auto', p: 2, minHeight: 0 }}>
        {messages.length === 0 ? (
          <Box
            sx={{
              height: '100%',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              flexDirection: 'column',
              color: 'text.secondary',
            }}
          >
            <StorageIcon sx={{ fontSize: 64, mb: 2, opacity: 0.5 }} />
            <Typography variant="h6">SQL Query Assistant</Typography>
            <Typography variant="body2">
              Ask questions about SQL or describe what you want to query.
            </Typography>
            <Typography variant="body2" sx={{ mt: 1 }}>
              Examples:
            </Typography>
            <Typography variant="body2" color="primary">
              "Get all users who signed up last month"
            </Typography>
            <Typography variant="body2" color="primary">
              "Optimize: SELECT * FROM orders WHERE status = 'pending'"
            </Typography>
          </Box>
        ) : (
          <>
            {messages.map(renderMessage)}
            <div ref={messagesEndRef} />
          </>
        )}
      </Paper>

      {/* Error Alert */}
      {error && (
        <Alert severity="error" onClose={() => setError(null)} sx={{ flexShrink: 0 }}>
          {error}
        </Alert>
      )}

      {/* Input */}
      <Paper sx={{ p: 2, flexShrink: 0 }}>
        <Box component="form" onSubmit={handleSubmit} sx={{ display: 'flex', gap: 2 }}>
          <TextField
            fullWidth
            multiline
            maxRows={4}
            placeholder="Describe what you want to query or paste SQL to analyze..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            disabled={isLoading}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                handleSubmit(e);
              }
            }}
          />
          <Button
            type="submit"
            variant="contained"
            disabled={isLoading || !query.trim()}
            sx={{ minWidth: 100 }}
          >
            {isLoading ? <CircularProgress size={24} /> : <SendIcon />}
          </Button>
        </Box>
      </Paper>
    </Box>
  );
};

export default SQLQueryPage;
