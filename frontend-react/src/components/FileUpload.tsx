import { useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import {
  Box,
  Typography,
  IconButton,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  Chip,
  Stack,
} from '@mui/material';
import {
  CloudUpload as CloudUploadIcon,
  Delete as DeleteIcon,
  CheckCircle as CheckCircleIcon,
} from '@mui/icons-material';
import { CSVUploadResponse } from '../services/api';

interface FileUploadProps {
  onFileUpload: (file: File) => void;
  onClear: () => void;
  preview: CSVUploadResponse | null;
}

function FileUpload({ onFileUpload, onClear, preview }: FileUploadProps) {
  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles.length > 0) {
      onFileUpload(acceptedFiles[0]);
    }
  }, [onFileUpload]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'text/csv': ['.csv'],
    },
    multiple: false,
  });

  if (preview) {
    return (
      <Box>
        <Stack direction="row" spacing={2} alignItems="center" sx={{ mb: 2 }}>
          <CheckCircleIcon color="success" />
          <Typography variant="body1" fontWeight={500}>
            CSV Uploaded Successfully
          </Typography>
          <Chip label={`${preview.rows} rows`} size="small" color="primary" variant="outlined" />
          <Chip label={`${preview.columns.length} columns`} size="small" color="secondary" variant="outlined" />
          <IconButton onClick={onClear} color="error" size="small">
            <DeleteIcon />
          </IconButton>
        </Stack>

        <TableContainer component={Paper} variant="outlined" sx={{ maxHeight: 300 }}>
          <Table size="small" stickyHeader>
            <TableHead>
              <TableRow>
                {preview.columns.map((col) => (
                  <TableCell key={col} sx={{ fontWeight: 600, bgcolor: 'grey.100' }}>
                    {col}
                  </TableCell>
                ))}
              </TableRow>
            </TableHead>
            <TableBody>
              {preview.preview.slice(0, 5).map((row, idx) => (
                <TableRow key={idx} hover>
                  {preview.columns.map((col) => (
                    <TableCell key={col}>
                      {String(row[col] ?? '')}
                    </TableCell>
                  ))}
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>

        {preview.rows > 5 && (
          <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
            Showing 5 of {preview.rows} rows
          </Typography>
        )}
      </Box>
    );
  }

  return (
    <Box
      {...getRootProps()}
      sx={{
        border: '2px dashed',
        borderColor: isDragActive ? 'primary.main' : 'grey.300',
        borderRadius: 2,
        p: 4,
        textAlign: 'center',
        cursor: 'pointer',
        transition: 'all 0.2s ease',
        bgcolor: isDragActive ? 'primary.50' : 'grey.50',
        '&:hover': {
          borderColor: 'primary.main',
          bgcolor: 'primary.50',
        },
      }}
    >
      <input {...getInputProps()} />
      <CloudUploadIcon sx={{ fontSize: 48, color: 'primary.main', mb: 1 }} />
      <Typography variant="body1" gutterBottom>
        {isDragActive ? 'Drop the CSV file here' : 'Drag & drop a CSV file here'}
      </Typography>
      <Typography variant="body2" color="text.secondary">
        or click to select a file
      </Typography>
    </Box>
  );
}

export default FileUpload;
