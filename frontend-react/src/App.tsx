import { useState, useCallback } from 'react';
import {
  Container,
  Typography,
  Box,
  TextField,
  Button,
  Card,
  CardContent,
  Alert,
  CircularProgress,
  Chip,
  Stack,
  Divider,
  Accordion,
  AccordionSummary,
  AccordionDetails,
} from '@mui/material';
import {
  Send as SendIcon,
  ExpandMore as ExpandMoreIcon,
  Storage as StorageIcon,
  TableChart as TableChartIcon,
  Code as CodeIcon,
} from '@mui/icons-material';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneLight } from 'react-syntax-highlighter/dist/esm/styles/prism';

import FileUpload from './components/FileUpload';
import ResultDisplay from './components/ResultDisplay';
import { api, QueryResponse, CSVUploadResponse } from './services/api';

const DEFAULT_QUERY = "Write a SQL query that selects all customers who made a purchase in the last month and include name, email, and order amount.";

function App() {
  const [query, setQuery] = useState(DEFAULT_QUERY);
  const [csvData, setCsvData] = useState<Record<string, unknown>[] | null>(null);
  const [csvPreview, setCsvPreview] = useState<CSVUploadResponse | null>(null);
  const [result, setResult] = useState<QueryResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleFileUpload = useCallback(async (file: File) => {
    try {
      setLoading(true);
      setError(null);
      const response = await api.uploadCSV(file);
      if (response.success) {
        setCsvData(response.data);
        setCsvPreview(response);
      } else {
        setError(response.error || 'Failed to upload CSV');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to upload CSV');
    } finally {
      setLoading(false);
    }
  }, []);

  const handleClearCSV = useCallback(() => {
    setCsvData(null);
    setCsvPreview(null);
  }, []);

  const handleSubmit = useCallback(async () => {
    if (!query.trim()) {
      setError('Please enter a query');
      return;
    }

    try {
      setLoading(true);
      setError(null);
      setResult(null);
      const response = await api.query(query, csvData || undefined);
      setResult(response);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Query failed');
    } finally {
      setLoading(false);
    }
  }, [query, csvData]);

  const handleKeyPress = useCallback((e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && e.ctrlKey) {
      handleSubmit();
    }
  }, [handleSubmit]);

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 4 }}>
      <Container maxWidth="lg">
        {/* Header */}
        <Box sx={{ mb: 4, textAlign: 'center' }}>
          <Typography variant="h3" component="h1" gutterBottom fontWeight={700}>
            IntelliQuery
          </Typography>
          <Typography variant="subtitle1" color="text.secondary">
            SQL + MongoDB + CSV Assistant powered by LangChain
          </Typography>
        </Box>

        <Stack spacing={3}>
          {/* CSV Upload Section */}
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <TableChartIcon color="primary" />
                1. Upload CSV (Optional)
              </Typography>
              <FileUpload
                onFileUpload={handleFileUpload}
                onClear={handleClearCSV}
                preview={csvPreview}
              />
            </CardContent>
          </Card>

          {/* Query Input Section */}
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <CodeIcon color="primary" />
                2. Ask Your Question
              </Typography>
              <TextField
                fullWidth
                multiline
                rows={4}
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={handleKeyPress}
                placeholder="Enter natural language, SQL, MongoDB query, or CSV analysis request..."
                variant="outlined"
                sx={{ mb: 2 }}
              />
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <Typography variant="caption" color="text.secondary">
                  Press Ctrl+Enter to submit
                </Typography>
                <Button
                  variant="contained"
                  size="large"
                  onClick={handleSubmit}
                  disabled={loading}
                  startIcon={loading ? <CircularProgress size={20} color="inherit" /> : <SendIcon />}
                >
                  {loading ? 'Processing...' : 'Run Query'}
                </Button>
              </Box>
            </CardContent>
          </Card>

          {/* Error Display */}
          {error && (
            <Alert severity="error" onClose={() => setError(null)}>
              {error}
            </Alert>
          )}

          {/* Results Section */}
          {result && (
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  <StorageIcon color="primary" />
                  Results
                </Typography>
                <ResultDisplay result={result} />

                {/* Generated Query/Code */}
                {result.meta && (
                  <Box sx={{ mt: 3 }}>
                    <Divider sx={{ mb: 2 }} />
                    <Accordion defaultExpanded>
                      <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                        <Typography fontWeight={600}>Generated Query / Code</Typography>
                      </AccordionSummary>
                      <AccordionDetails>
                        <SyntaxHighlighter
                          language={getCodeLanguage(result)}
                          style={oneLight}
                          customStyle={{ borderRadius: 8 }}
                        >
                          {result.meta}
                        </SyntaxHighlighter>
                      </AccordionDetails>
                    </Accordion>
                  </Box>
                )}
              </CardContent>
            </Card>
          )}
        </Stack>

        {/* Footer */}
        <Box sx={{ mt: 4, textAlign: 'center' }}>
          <Typography variant="body2" color="text.secondary">
            Built with Django + React + LangChain
          </Typography>
        </Box>
      </Container>
    </Box>
  );
}

function getCodeLanguage(result: QueryResponse): string {
  if (result.type === 'sql') return 'sql';
  if (result.type === 'mongo') return 'javascript';
  return 'python';
}

export default App;
