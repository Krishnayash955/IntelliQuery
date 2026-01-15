import React, { useState, useEffect } from 'react';
import {
  Box,
  List,
  ListItem,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  IconButton,
  Typography,
  Divider,
  Button,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  Tooltip,
} from '@mui/material';
import {
  Storage as SQLIcon,
  CloudQueue as MongoIcon,
  TableChart as CSVIcon,
  Delete as DeleteIcon,
  Edit as EditIcon,
  Chat as ChatIcon,
  Add as AddIcon,
} from '@mui/icons-material';
import { api, ChatSession } from '../services/api';

interface ChatSidebarProps {
  open: boolean;
  currentSession: ChatSession | null;
  onSessionSelect: (session: ChatSession | null) => void;
  onRefresh: () => void;
}

const DRAWER_WIDTH = 280;

const ChatSidebar: React.FC<ChatSidebarProps> = ({
  open,
  currentSession,
  onSessionSelect,
  onRefresh,
}) => {
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [editSession, setEditSession] = useState<ChatSession | null>(null);
  const [editTitle, setEditTitle] = useState('');

  const loadSessions = async () => {
    setIsLoading(true);
    try {
      const data = await api.chat.listSessions();
      setSessions(data);
    } catch (error) {
      console.error('Failed to load sessions:', error);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    if (open) {
      loadSessions();
    }
  }, [open]);

  const handleUpdateSession = async () => {
    if (!editSession) return;
    try {
      const updated = await api.chat.updateSession(editSession.id, {
        title: editTitle,
      });
      setSessions((prev) =>
        prev.map((s) => (s.id === updated.id ? updated : s))
      );
      if (currentSession?.id === updated.id) {
        onSessionSelect(updated);
      }
      setEditSession(null);
      setEditTitle('');
    } catch (error) {
      console.error('Failed to update session:', error);
    }
  };

  const handleDeleteSession = async (sessionId: string) => {
    try {
      console.log('Deleting session:', sessionId);
      await api.chat.deleteSession(sessionId);
      console.log('Session deleted successfully');
      setSessions((prev) => prev.filter((s) => s.id !== sessionId));
      if (currentSession?.id === sessionId) {
        onSessionSelect(null);
      }
      // Reload sessions to ensure we have the latest data
      loadSessions();
    } catch (error) {
      console.error('Failed to delete session:', error);
    }
  };

  const getSessionIcon = (dbType: string) => {
    switch (dbType) {
      case 'sql':
        return <SQLIcon color="primary" />;
      case 'mongodb':
        return <MongoIcon color="success" />;
      case 'csv':
        return <CSVIcon color="warning" />;
      default:
        return <ChatIcon />;
    }
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    const now = new Date();
    const diffDays = Math.floor((now.getTime() - date.getTime()) / (1000 * 60 * 60 * 24));
    
    if (diffDays === 0) return 'Today';
    if (diffDays === 1) return 'Yesterday';
    if (diffDays < 7) return `${diffDays} days ago`;
    return date.toLocaleDateString();
  };

  return (
    <Box
      sx={{
        width: open ? DRAWER_WIDTH : 0,
        flexShrink: 0,
        transition: (theme) =>
          theme.transitions.create('width', {
            easing: theme.transitions.easing.easeOut,
            duration: theme.transitions.duration.enteringScreen,
          }),
        overflow: 'hidden',
      }}
    >
      <Box
        sx={{
          width: DRAWER_WIDTH,
          height: '100%',
          borderRight: '1px solid',
          borderColor: 'divider',
          backgroundColor: 'grey.50',
          display: 'flex',
          flexDirection: 'column',
        }}
      >
        <Box sx={{ p: 2, backgroundColor: 'background.paper' }}>
          <Button
            fullWidth
            variant="contained"
            startIcon={<AddIcon />}
            onClick={() => {
              onSessionSelect(null);
              onRefresh();
            }}
          >
            New Chat
          </Button>
        </Box>

        <Divider />

      <List sx={{ overflow: 'auto', flexGrow: 1 }}>
        {sessions.length === 0 && !isLoading && (
          <Typography
            variant="body2"
            color="text.secondary"
            sx={{ p: 2, textAlign: 'center' }}
          >
            No chat sessions yet
          </Typography>
        )}

        {sessions.map((session) => (
          <ListItem
            key={session.id}
            disablePadding
            secondaryAction={
              <Box>
                <Tooltip title="Edit">
                  <IconButton
                    size="small"
                    onClick={(e) => {
                      e.stopPropagation();
                      setEditSession(session);
                      setEditTitle(session.title);
                    }}
                  >
                    <EditIcon fontSize="small" />
                  </IconButton>
                </Tooltip>
                <Tooltip title="Delete">
                  <IconButton
                    size="small"
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDeleteSession(session.id);
                    }}
                  >
                    <DeleteIcon fontSize="small" />
                  </IconButton>
                </Tooltip>
              </Box>
            }
          >
            <ListItemButton
              selected={currentSession?.id === session.id}
              onClick={() => onSessionSelect(session)}
            >
              <ListItemIcon>{getSessionIcon(session.db_type)}</ListItemIcon>
              <ListItemText
                primary={session.title}
                secondary={`${session.message_count} messages • ${formatDate(session.updated_at)}`}
                primaryTypographyProps={{
                  noWrap: true,
                  style: { maxWidth: 140 },
                }}
              />
            </ListItemButton>
          </ListItem>
        ))}
      </List>

      {/* Edit Session Dialog */}
      <Dialog
        open={!!editSession}
        onClose={() => setEditSession(null)}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>Edit Chat Title</DialogTitle>
        <DialogContent>
          <TextField
            fullWidth
            label="Title"
            value={editTitle}
            onChange={(e) => setEditTitle(e.target.value)}
            margin="normal"
            autoFocus
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setEditSession(null)}>Cancel</Button>
          <Button onClick={handleUpdateSession} variant="contained">
            Save
          </Button>
        </DialogActions>
      </Dialog>
      </Box>
    </Box>
  );
};

export default ChatSidebar;
