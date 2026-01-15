import {
  Box,
  Typography,
  Chip,
  Stack,
  Alert,
  Accordion,
  AccordionSummary,
  AccordionDetails,
  Paper,
} from '@mui/material';
import { ExpandMore as ExpandMoreIcon } from '@mui/icons-material';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneLight } from 'react-syntax-highlighter/dist/esm/styles/prism';
import { QueryResponse } from '../services/api';

interface ResultDisplayProps {
  result: QueryResponse;
}

function ResultDisplay({ result }: ResultDisplayProps) {
  // Error handling
  if (result.error) {
    return <Alert severity="error">{result.error}</Alert>;
  }

  // SQL Result
  if (result.type === 'sql') {
    return <SQLResult result={result} />;
  }

  // MongoDB Result
  if (result.type === 'mongo') {
    return <MongoResult result={result} />;
  }

  // CSV Result
  if (result.type === 'csv') {
    return <CSVResult result={result} />;
  }

  // Fallback
  return (
    <Paper variant="outlined" sx={{ p: 2 }}>
      <Typography>
        {typeof result.data === 'string' ? result.data : JSON.stringify(result.data, null, 2)}
      </Typography>
    </Paper>
  );
}

function SQLResult({ result }: { result: QueryResponse }) {
  return (
    <Box>
      <Stack direction="row" spacing={1} sx={{ mb: 2 }}>
        <Chip label="SQL" color="primary" />
        <Chip label={result.mode || 'generation'} variant="outlined" />
      </Stack>

      {/* Detected Tables */}
      {result.tables && result.tables.length > 0 && (
        <Box sx={{ mb: 2 }}>
          <Typography variant="subtitle2" color="text.secondary" gutterBottom>
            Detected Tables
          </Typography>
          <Stack direction="row" spacing={1} flexWrap="wrap">
            {result.tables.map((table) => (
              <Chip key={table} label={table} size="small" variant="outlined" />
            ))}
          </Stack>
        </Box>
      )}

      {/* Schema Info */}
      {result.schemas && (
        <Accordion>
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography fontWeight={500}>Table Schemas & Samples</Typography>
          </AccordionSummary>
          <AccordionDetails>
            <SyntaxHighlighter
              language="text"
              style={oneLight}
              customStyle={{ borderRadius: 8, fontSize: '0.85rem' }}
            >
              {result.schemas}
            </SyntaxHighlighter>
          </AccordionDetails>
        </Accordion>
      )}

      {/* Generated SQL */}
      {result.mode === 'generation' && result.generated_sql && (
        <Box sx={{ mt: 2 }}>
          <Typography variant="subtitle2" color="text.secondary" gutterBottom>
            Generated SQL
          </Typography>
          <SyntaxHighlighter
            language="sql"
            style={oneLight}
            customStyle={{ borderRadius: 8 }}
          >
            {result.generated_sql}
          </SyntaxHighlighter>
        </Box>
      )}

      {/* Analysis */}
      {result.mode === 'analysis' && result.analysis && (
        <Box sx={{ mt: 2 }}>
          <Typography variant="subtitle2" color="text.secondary" gutterBottom>
            SQL Analysis & Optimization
          </Typography>
          <Paper variant="outlined" sx={{ p: 2 }}>
            <Typography component="pre" sx={{ whiteSpace: 'pre-wrap', fontFamily: 'inherit' }}>
              {result.analysis}
            </Typography>
          </Paper>
        </Box>
      )}
    </Box>
  );
}

function MongoResult({ result }: { result: QueryResponse }) {
  return (
    <Box>
      <Stack direction="row" spacing={1} sx={{ mb: 2 }}>
        <Chip label="MongoDB" color="secondary" />
        <Chip label={result.mode || 'generation'} variant="outlined" />
      </Stack>

      {/* Detected Collections */}
      {result.collections && result.collections.length > 0 && (
        <Box sx={{ mb: 2 }}>
          <Typography variant="subtitle2" color="text.secondary" gutterBottom>
            Detected Collections
          </Typography>
          <Stack direction="row" spacing={1} flexWrap="wrap">
            {result.collections.map((coll) => (
              <Chip key={coll} label={coll} size="small" variant="outlined" />
            ))}
          </Stack>
        </Box>
      )}

      {/* Virtual Collections */}
      {result.virtual_collections && Object.keys(result.virtual_collections).length > 0 && (
        <Accordion>
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography fontWeight={500}>Virtual Collections (Inferred Schemas)</Typography>
          </AccordionSummary>
          <AccordionDetails>
            {Object.entries(result.virtual_collections).map(([name, data]) => (
              <Box key={name} sx={{ mb: 2 }}>
                <Typography variant="subtitle2" gutterBottom>
                  Collection: {name}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  Schema:
                </Typography>
                <SyntaxHighlighter
                  language="json"
                  style={oneLight}
                  customStyle={{ borderRadius: 8, fontSize: '0.8rem' }}
                >
                  {JSON.stringify(data.schema, null, 2)}
                </SyntaxHighlighter>
                <Typography variant="caption" color="text.secondary">
                  Sample Documents:
                </Typography>
                <SyntaxHighlighter
                  language="json"
                  style={oneLight}
                  customStyle={{ borderRadius: 8, fontSize: '0.8rem' }}
                >
                  {JSON.stringify(data.samples?.slice(0, 3) || [], null, 2)}
                </SyntaxHighlighter>
              </Box>
            ))}
          </AccordionDetails>
        </Accordion>
      )}

      {/* Generated Query */}
      {result.mode === 'generation' && result.generated_query && (
        <Box sx={{ mt: 2 }}>
          <Typography variant="subtitle2" color="text.secondary" gutterBottom>
            Generated MongoDB Query
          </Typography>
          <SyntaxHighlighter
            language="javascript"
            style={oneLight}
            customStyle={{ borderRadius: 8 }}
          >
            {result.generated_query}
          </SyntaxHighlighter>
        </Box>
      )}

      {/* Analysis Mode */}
      {result.mode === 'analysis' && (
        <>
          {result.original_input && (
            <Box sx={{ mt: 2 }}>
              <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                Original Query
              </Typography>
              <SyntaxHighlighter
                language="javascript"
                style={oneLight}
                customStyle={{ borderRadius: 8 }}
              >
                {result.original_input}
              </SyntaxHighlighter>
            </Box>
          )}

          {result.generated_query && (
            <Box sx={{ mt: 2 }}>
              <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                Optimized MongoDB Query
              </Typography>
              <SyntaxHighlighter
                language="javascript"
                style={oneLight}
                customStyle={{ borderRadius: 8 }}
              >
                {result.generated_query}
              </SyntaxHighlighter>
            </Box>
          )}

          {result.analysis && (
            <Box sx={{ mt: 2 }}>
              <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                Analysis & Optimization Details
              </Typography>
              <Paper variant="outlined" sx={{ p: 2 }}>
                <Typography component="pre" sx={{ whiteSpace: 'pre-wrap', fontFamily: 'inherit' }}>
                  {result.analysis}
                </Typography>
              </Paper>
            </Box>
          )}
        </>
      )}
    </Box>
  );
}

function CSVResult({ result }: { result: QueryResponse }) {
  return (
    <Box>
      <Stack direction="row" spacing={1} sx={{ mb: 2 }}>
        <Chip label="CSV Analysis" color="success" />
      </Stack>

      {/* Figures/Charts */}
      {result.figures && result.figures.length > 0 && (
        <Box sx={{ mb: 2 }}>
          <Typography variant="subtitle2" color="text.secondary" gutterBottom>
            Generated Charts
          </Typography>
          <Stack spacing={2}>
            {result.figures.map((fig, idx) => (
              <Paper key={idx} variant="outlined" sx={{ p: 2, textAlign: 'center' }}>
                <img
                  src={`data:image/png;base64,${fig}`}
                  alt={`Chart ${idx + 1}`}
                  style={{ maxWidth: '100%', height: 'auto', borderRadius: 8 }}
                />
              </Paper>
            ))}
          </Stack>
        </Box>
      )}

      {/* Data Output */}
      {result.result !== undefined && result.result !== null && (
        <Box sx={{ mt: 2 }}>
          <Typography variant="subtitle2" color="text.secondary" gutterBottom>
            Data Output
          </Typography>
          <Paper variant="outlined" sx={{ p: 2, overflow: 'auto' }}>
            {typeof result.result === 'object' ? (
              <SyntaxHighlighter
                language="json"
                style={oneLight}
                customStyle={{ borderRadius: 8 }}
              >
                {JSON.stringify(result.result, null, 2)}
              </SyntaxHighlighter>
            ) : (
              <Typography>{String(result.result)}</Typography>
            )}
          </Paper>
        </Box>
      )}
    </Box>
  );
}

export default ResultDisplay;
