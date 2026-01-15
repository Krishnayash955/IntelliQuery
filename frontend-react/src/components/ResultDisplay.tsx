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
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
} from '@mui/material';
import { ExpandMore as ExpandMoreIcon } from '@mui/icons-material';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneLight, vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { QueryResponse } from '../services/api';

interface ResultDisplayProps {
  result: QueryResponse;
}

function ResultDisplay({ result }: ResultDisplayProps) {
  // Debug logging
  console.log('ResultDisplay received:', result);
  console.log('execution_result:', result.execution_result);
  console.log('columns:', result.columns);
  console.log('row_count:', result.row_count);
  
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
        {typeof result.result === 'string' ? result.result : JSON.stringify(result.result, null, 2)}
      </Typography>
    </Paper>
  );
}

function SQLResult({ result }: { result: QueryResponse }) {
  // For advice mode, show the advice directly
  if (result.mode === 'advice' && result.advice) {
    return (
      <Box>
        <Stack direction="row" spacing={1} sx={{ mb: 2 }}>
          <Chip label="SQL" color="primary" />
          <Chip label="Database Recommendations" variant="outlined" color="info" />
        </Stack>
        
        {/* Database Tables */}
        {result.tables && result.tables.length > 0 && (
          <Box sx={{ mb: 2 }}>
            <Typography variant="subtitle2" color="text.secondary" gutterBottom>
              Analyzed Tables ({result.tables.length})
            </Typography>
            <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
              {result.tables.slice(0, 20).map((table) => (
                <Chip key={table} label={table} size="small" variant="outlined" />
              ))}
              {result.tables.length > 20 && (
                <Chip label={`+${result.tables.length - 20} more`} size="small" color="default" />
              )}
            </Stack>
          </Box>
        )}
        
        {/* Advice Content with Markdown Rendering */}
        <Paper variant="outlined" sx={{ p: 3, bgcolor: 'background.default' }}>
          <Box
            sx={{
              '& h1': { 
                fontSize: '2rem', 
                fontWeight: 700, 
                mt: 3, 
                mb: 2, 
                color: 'primary.main',
                borderBottom: '2px solid',
                borderColor: 'primary.main',
                pb: 1
              },
              '& h2': { 
                fontSize: '1.6rem', 
                fontWeight: 700, 
                mt: 3, 
                mb: 2, 
                color: 'text.primary'
              },
              '& h3': { 
                fontSize: '1.3rem', 
                fontWeight: 600, 
                mt: 2.5, 
                mb: 1.5, 
                color: 'text.primary' 
              },
              '& h4': { 
                fontSize: '1.1rem', 
                fontWeight: 600, 
                mt: 2, 
                mb: 1,
                color: 'text.primary'
              },
              '& p': { 
                mb: 2, 
                lineHeight: 1.8,
                fontSize: '1rem',
                color: 'text.primary'
              },
              '& ul, & ol': { 
                mb: 2, 
                pl: 4,
                '& li': {
                  mb: 1,
                  lineHeight: 1.7,
                  fontSize: '1rem',
                  color: 'text.primary'
                }
              },
              '& strong': {
                fontWeight: 700,
                color: 'text.primary'
              },
              '& em': {
                fontStyle: 'italic',
                color: 'text.primary'
              },
              '& code': {
                backgroundColor: 'rgba(175, 184, 193, 0.2)',
                padding: '3px 6px',
                borderRadius: '4px',
                fontFamily: '"Fira Code", "Consolas", "Monaco", monospace',
                fontSize: '0.9em',
                color: '#d73a49',
                fontWeight: 500,
                border: '1px solid rgba(175, 184, 193, 0.3)'
              },
              '& pre': {
                backgroundColor: '#1e1e1e',
                borderRadius: '8px',
                p: 2.5,
                overflow: 'auto',
                mb: 2.5,
                border: '1px solid rgba(255, 255, 255, 0.1)',
                boxShadow: '0 2px 8px rgba(0,0,0,0.15)'
              },
              '& pre code': {
                backgroundColor: 'transparent',
                color: '#d4d4d4',
                padding: 0,
                fontFamily: '"Fira Code", "Consolas", "Monaco", monospace',
                fontSize: '0.95em',
                border: 'none',
                fontWeight: 400,
                lineHeight: 1.6
              },
              '& blockquote': {
                borderLeft: '4px solid',
                borderColor: 'primary.main',
                pl: 2,
                ml: 0,
                my: 2,
                fontStyle: 'italic',
                color: 'text.secondary',
                backgroundColor: 'rgba(25, 118, 210, 0.05)',
                py: 1
              },
              '& hr': {
                my: 3,
                borderColor: 'divider',
                borderWidth: 1
              },
              '& table': {
                borderCollapse: 'collapse',
                width: '100%',
                mb: 2.5,
                border: '1px solid',
                borderColor: 'divider'
              },
              '& th, & td': {
                border: '1px solid',
                borderColor: 'divider',
                padding: '10px 14px',
                textAlign: 'left'
              },
              '& th': {
                backgroundColor: 'action.hover',
                fontWeight: 700,
                color: 'text.primary'
              },
              '& a': {
                color: 'primary.main',
                textDecoration: 'none',
                '&:hover': {
                  textDecoration: 'underline'
                }
              }
            }}
          >
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{
                code({ node, inline, className, children, ...props }) {
                  const match = /language-(\w+)/.exec(className || '');
                  const language = match ? match[1] : '';
                  
                  return !inline ? (
                    <SyntaxHighlighter
                      style={vscDarkPlus}
                      language={language || 'sql'}
                      PreTag="div"
                      customStyle={{
                        borderRadius: 8,
                        margin: 0,
                        fontSize: '0.9em',
                      }}
                      {...props}
                    >
                      {String(children).replace(/\n$/, '')}
                    </SyntaxHighlighter>
                  ) : (
                    <code className={className} {...props}>
                      {children}
                    </code>
                  );
                },
              }}
            >
              {result.advice}
            </ReactMarkdown>
          </Box>
        </Paper>
      </Box>
    );
  }
  
  return (
    <Box>
      <Stack direction="row" spacing={1} sx={{ mb: 2 }}>
        <Chip label="SQL" color="primary" />
        <Chip label={result.mode || 'generation'} variant="outlined" />
        {result.row_count !== undefined && (
          <Chip label={`${result.row_count} rows`} color="success" size="small" />
        )}
      </Stack>

      {/* Error Display */}
      {result.error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {result.error}
        </Alert>
      )}

      {/* Generated SQL */}
      {result.generated_sql && (
        <Box sx={{ mb: 2 }}>
          <Typography variant="subtitle2" color="text.secondary" gutterBottom>
            {result.mode === 'generation' ? 'Generated SQL' : 'Executed SQL'}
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

      {/* Execution Results - Data Table */}
      {result.execution_result && result.execution_result.length > 0 && (
        <Box sx={{ mb: 2 }}>
          <Typography variant="subtitle2" color="text.secondary" gutterBottom>
            Query Results ({result.row_count} rows)
          </Typography>
          <TableContainer component={Paper} variant="outlined" sx={{ maxHeight: 400 }}>
            <Table stickyHeader size="small">
              <TableHead>
                <TableRow>
                  {result.columns?.map((col) => (
                    <TableCell key={col} sx={{ fontWeight: 'bold', bgcolor: 'grey.100' }}>
                      {col}
                    </TableCell>
                  ))}
                </TableRow>
              </TableHead>
              <TableBody>
                {result.execution_result.map((row, idx) => (
                  <TableRow key={idx} hover>
                    {result.columns?.map((col) => (
                      <TableCell key={col}>
                        {row[col] === null ? <em style={{ color: '#999' }}>NULL</em> : String(row[col])}
                      </TableCell>
                    ))}
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </Box>
      )}

      {/* No Results Message */}
      {result.execution_result && result.execution_result.length === 0 && (
        <Alert severity="info" sx={{ mb: 2 }}>
          Query executed successfully but returned no rows.
        </Alert>
      )}

      {/* Analysis (for non-execution mode or additional insights) */}
      {result.analysis && !result.execution_result && (
        <Box sx={{ mb: 2 }}>
          <Typography variant="subtitle2" color="text.secondary" gutterBottom>
            Analysis
          </Typography>
          <Paper variant="outlined" sx={{ p: 2 }}>
            <Typography component="pre" sx={{ whiteSpace: 'pre-wrap', fontFamily: 'inherit' }}>
              {result.analysis}
            </Typography>
          </Paper>
        </Box>
      )}

      {/* Detected Tables */}
      {result.tables && result.tables.length > 0 && (
        <Box sx={{ mb: 2 }}>
          <Typography variant="subtitle2" color="text.secondary" gutterBottom>
            Tables Referenced
          </Typography>
          <Stack direction="row" spacing={1} flexWrap="wrap">
            {result.tables.map((table) => (
              <Chip key={table} label={table} size="small" variant="outlined" />
            ))}
          </Stack>
        </Box>
      )}

      {/* Schema Info (only show if no execution results) */}
      {result.schemas && !result.execution_result && (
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

      {/* Optimization Info */}
      {result.optimization && (
        <Accordion>
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography fontWeight={500}>Query Optimization</Typography>
          </AccordionSummary>
          <AccordionDetails>
            {result.optimization.explanation && (
              <Box sx={{ mb: 2 }}>
                <Typography variant="subtitle2" color="text.secondary" gutterBottom>Explanation</Typography>
                <Box sx={{ 
                  '& p': { margin: '0.5em 0', color: 'text.primary' },
                  '& ul, & ol': { pl: 2, my: 1 },
                  '& li': { mb: 0.5, color: 'text.primary' },
                  '& code': { 
                    backgroundColor: '#e8e8e8', 
                    color: '#c7254e',
                    px: 0.75, 
                    py: 0.25, 
                    borderRadius: 0.5, 
                    fontFamily: '"Fira Code", "Consolas", monospace', 
                    fontSize: '0.85em' 
                  }
                }}>
                  <ReactMarkdown 
                    remarkPlugins={[remarkGfm]}
                    components={{
                      code({ node, inline, className, children, ...props }: any) {
                        const match = /language-(\w+)/.exec(className || '');
                        const language = match ? match[1] : 'sql';
                        
                        return !inline ? (
                          <SyntaxHighlighter
                            style={oneLight}
                            language={language}
                            PreTag="div"
                            customStyle={{ borderRadius: 8, margin: '0.5em 0', fontSize: '0.9em', border: '1px solid #ddd' }}
                          >
                            {String(children).replace(/\n$/, '')}
                          </SyntaxHighlighter>
                        ) : (
                          <code className={className} {...props}>
                            {children}
                          </code>
                        );
                      },
                    }}
                  >
                    {result.optimization.explanation}
                  </ReactMarkdown>
                </Box>
              </Box>
            )}
            {result.optimization.issues && result.optimization.issues !== 'None' && (
              <Box sx={{ mb: 2 }}>
                <Typography variant="subtitle2" color="warning.main" gutterBottom>Issues Found</Typography>
                <Box sx={{ 
                  '& p': { margin: '0.5em 0', color: 'text.primary' },
                  '& ul, & ol': { pl: 2, my: 1 },
                  '& li': { mb: 0.5, color: 'text.primary' },
                  '& code': { 
                    backgroundColor: '#e8e8e8', 
                    color: '#c7254e',
                    px: 0.75, 
                    py: 0.25, 
                    borderRadius: 0.5, 
                    fontFamily: '"Fira Code", "Consolas", monospace', 
                    fontSize: '0.85em' 
                  }
                }}>
                  <ReactMarkdown 
                    remarkPlugins={[remarkGfm]}
                    components={{
                      code({ node, inline, className, children, ...props }: any) {
                        const match = /language-(\w+)/.exec(className || '');
                        const language = match ? match[1] : 'sql';
                        
                        return !inline ? (
                          <SyntaxHighlighter
                            style={oneLight}
                            language={language}
                            PreTag="div"
                            customStyle={{ borderRadius: 8, margin: '0.5em 0', fontSize: '0.9em', border: '1px solid #ddd' }}
                          >
                            {String(children).replace(/\n$/, '')}
                          </SyntaxHighlighter>
                        ) : (
                          <code className={className} {...props}>
                            {children}
                          </code>
                        );
                      },
                    }}
                  >
                    {result.optimization.issues}
                  </ReactMarkdown>
                </Box>
              </Box>
            )}
            {result.optimization.optimized_sql && result.optimization.optimized_sql !== 'No optimization needed' && (
              <Box sx={{ mb: 2 }}>
                <Typography variant="subtitle2" color="success.main" gutterBottom>Optimized SQL</Typography>
                <SyntaxHighlighter
                  language="sql"
                  style={oneLight}
                  customStyle={{ borderRadius: 8, fontSize: '0.85rem', border: '1px solid #ddd' }}
                >
                  {result.optimization.optimized_sql.replace(/```sql\n?/g, '').replace(/```\n?/g, '').trim()}
                </SyntaxHighlighter>
              </Box>
            )}
            {result.optimization.index_suggestions && result.optimization.index_suggestions !== 'None' && (
              <Box>
                <Typography variant="subtitle2" color="info.main" gutterBottom>Index Suggestions</Typography>
                <Box sx={{ 
                  '& p': { margin: '0.5em 0', color: 'text.primary' },
                  '& ul, & ol': { pl: 2, my: 1 },
                  '& li': { mb: 0.5, color: 'text.primary' },
                  '& code': { 
                    backgroundColor: '#e8e8e8', 
                    color: '#c7254e',
                    px: 0.75, 
                    py: 0.25, 
                    borderRadius: 0.5, 
                    fontFamily: '"Fira Code", "Consolas", monospace', 
                    fontSize: '0.85em' 
                  }
                }}>
                  <ReactMarkdown 
                    remarkPlugins={[remarkGfm]}
                    components={{
                      code({ node, inline, className, children, ...props }: any) {
                        const match = /language-(\w+)/.exec(className || '');
                        const language = match ? match[1] : 'sql';
                        
                        return !inline ? (
                          <SyntaxHighlighter
                            style={oneLight}
                            language={language}
                            PreTag="div"
                            customStyle={{ borderRadius: 8, margin: '0.5em 0', fontSize: '0.9em', border: '1px solid #ddd' }}
                          >
                            {String(children).replace(/\n$/, '')}
                          </SyntaxHighlighter>
                        ) : (
                          <code className={className} {...props}>
                            {children}
                          </code>
                        );
                      },
                    }}
                  >
                    {result.optimization.index_suggestions}
                  </ReactMarkdown>
                </Box>
              </Box>
            )}
          </AccordionDetails>
        </Accordion>
      )}
    </Box>
  );
}

function MongoResult({ result }: { result: QueryResponse }) {
  // For advice mode, show the advice directly with markdown
  if (result.mode === 'advice' && result.advice) {
    return (
      <Box>
        <Stack direction="row" spacing={1} sx={{ mb: 2 }}>
          <Chip label="MongoDB" color="secondary" />
          <Chip label="Database Recommendations" variant="outlined" color="info" />
        </Stack>
        
        {/* Collections */}
        {result.collections && result.collections.length > 0 && (
          <Box sx={{ mb: 2 }}>
            <Typography variant="subtitle2" color="text.secondary" gutterBottom>
              Analyzed Collections ({result.collections.length})
            </Typography>
            <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
              {result.collections.slice(0, 20).map((coll) => (
                <Chip key={coll} label={coll} size="small" variant="outlined" />
              ))}
              {result.collections.length > 20 && (
                <Chip label={`+${result.collections.length - 20} more`} size="small" color="default" />
              )}
            </Stack>
          </Box>
        )}
        
        {/* Advice Content with Markdown */}
        <Paper variant="outlined" sx={{ p: 3 }}>
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            components={{
              code: ({ node, inline, className, children, ...props }: CodeProps) => {
                const match = /language-(\w+)/.exec(className || '');
                const language = match ? match[1] : '';
                
                return !inline && language ? (
                  <SyntaxHighlighter
                    language={language}
                    style={oneLight}
                    customStyle={{ borderRadius: 8, marginTop: 8, marginBottom: 8 }}
                    {...props}
                  >
                    {String(children).replace(/\n$/, '')}
                  </SyntaxHighlighter>
                ) : (
                  <code 
                    className={className} 
                    style={{
                      backgroundColor: '#f5f5f5',
                      padding: '2px 6px',
                      borderRadius: 4,
                      fontFamily: 'monospace',
                      fontSize: '0.9em'
                    }}
                    {...props}
                  >
                    {children}
                  </code>
                );
              },
              a: ({ node, ...props }) => (
                <a {...props} style={{ color: '#1976d2', textDecoration: 'underline' }} target="_blank" rel="noopener noreferrer" />
              ),
              h1: ({ node, ...props }) => <Typography variant="h5" component="h1" gutterBottom sx={{ mt: 2 }} {...props} />,
              h2: ({ node, ...props }) => <Typography variant="h6" component="h2" gutterBottom sx={{ mt: 2 }} {...props} />,
              h3: ({ node, ...props }) => <Typography variant="subtitle1" component="h3" gutterBottom sx={{ mt: 1.5, fontWeight: 600 }} {...props} />,
              p: ({ node, ...props }) => <Typography paragraph {...props} />,
              ul: ({ node, ...props }) => <Box component="ul" sx={{ pl: 3, my: 1 }} {...props} />,
              ol: ({ node, ...props }) => <Box component="ol" sx={{ pl: 3, my: 1 }} {...props} />,
              li: ({ node, ...props }) => <Box component="li" sx={{ mb: 0.5 }} {...props} />,
            }}
          >
            {result.advice}
          </ReactMarkdown>
        </Paper>
      </Box>
    );
  }
  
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
            {Object.entries(result.virtual_collections).map(([name, data]) => {
              const collData = data as { schema?: unknown; samples?: unknown[] };
              return (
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
                    {JSON.stringify(collData.schema, null, 2)}
                  </SyntaxHighlighter>
                  <Typography variant="caption" color="text.secondary">
                    Sample Documents:
                  </Typography>
                  <SyntaxHighlighter
                    language="json"
                    style={oneLight}
                    customStyle={{ borderRadius: 8, fontSize: '0.8rem' }}
                  >
                    {JSON.stringify(collData.samples?.slice(0, 3) || [], null, 2)}
                  </SyntaxHighlighter>
                </Box>
              );
            })}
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
              <Paper variant="outlined" sx={{ p: 3 }}>
                <ReactMarkdown
                  remarkPlugins={[remarkGfm]}
                  components={{
                    code: ({ node, inline, className, children, ...props }: CodeProps) => {
                      const match = /language-(\w+)/.exec(className || '');
                      const language = match ? match[1] : '';
                      
                      return !inline && language ? (
                        <SyntaxHighlighter
                          language={language}
                          style={oneLight}
                          customStyle={{ borderRadius: 8, marginTop: 8, marginBottom: 8 }}
                          {...props}
                        >
                          {String(children).replace(/\n$/, '')}
                        </SyntaxHighlighter>
                      ) : (
                        <code 
                          className={className} 
                          style={{
                            backgroundColor: '#f5f5f5',
                            padding: '2px 6px',
                            borderRadius: 4,
                            fontFamily: 'monospace',
                            fontSize: '0.9em'
                          }}
                          {...props}
                        >
                          {children}
                        </code>
                      );
                    },
                    a: ({ node, ...props }) => (
                      <a {...props} style={{ color: '#1976d2', textDecoration: 'underline' }} target="_blank" rel="noopener noreferrer" />
                    ),
                    h1: ({ node, ...props }) => <Typography variant="h5" component="h1" gutterBottom sx={{ mt: 2 }} {...props} />,
                    h2: ({ node, ...props }) => <Typography variant="h6" component="h2" gutterBottom sx={{ mt: 2 }} {...props} />,
                    h3: ({ node, ...props }) => <Typography variant="subtitle1" component="h3" gutterBottom sx={{ mt: 1.5, fontWeight: 600 }} {...props} />,
                    p: ({ node, ...props }) => <Typography paragraph {...props} />,
                    ul: ({ node, ...props }) => <Box component="ul" sx={{ pl: 3, my: 1 }} {...props} />,
                    ol: ({ node, ...props }) => <Box component="ol" sx={{ pl: 3, my: 1 }} {...props} />,
                    li: ({ node, ...props }) => <Box component="li" sx={{ mb: 0.5 }} {...props} />,
                  }}
                >
                  {result.analysis}
                </ReactMarkdown>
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
