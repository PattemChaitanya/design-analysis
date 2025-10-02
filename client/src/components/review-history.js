import React, { useState } from "react";
import {
  Typography,
  Paper,
  Button,
  Box,
  List,
  ListItem,
  Divider,
  CircularProgress,
} from "@mui/material";
import { useDesign } from "../context";

function ReviewHistory() {
  const { reviewHistory, clearHistory } = useDesign();
  const [downloadingId, setDownloadingId] = useState(null);

  const formatDate = (timestamp) => {
    const date = new Date(timestamp);
    return date.toLocaleString();
  };

  const downloadReport = async (entry) => {
    if (!entry || !entry.result) return;

    setDownloadingId(entry.id);
    try {
      // Make a POST request to the download-report endpoint
      const response = await fetch(
        "http://localhost:5000/api/design/download-report",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            analysis_data: JSON.stringify(entry.result),
            file_name: `design_report_${entry.id}.pdf`,
          }),
        }
      );

      if (!response.ok) {
        throw new Error(`Server responded with ${response.status}`);
      }

      // Get the blob from the response
      const blob = await response.blob();

      // Create a download link for the PDF
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `design_report_${entry.id}.pdf`);
      document.body.appendChild(link);
      link.click();

      // Clean up
      window.URL.revokeObjectURL(url);
      document.body.removeChild(link);
    } catch (err) {
      console.error("Error downloading report:", err);
    } finally {
      setDownloadingId(null);
    }
  };

  return (
    <Box sx={{ p: 2 }}>
      <Box
        sx={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          mb: 2,
        }}
      >
        <Typography variant="h6">Design Review History</Typography>
        {reviewHistory.length > 0 && (
          <Button
            variant="outlined"
            color="secondary"
            size="small"
            onClick={clearHistory}
          >
            Clear History
          </Button>
        )}
      </Box>

      {reviewHistory.length === 0 ? (
        <Paper sx={{ p: 3, textAlign: "center" }}>
          <Typography variant="body1">No previous reviews found.</Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
            Your design review history will appear here.
          </Typography>
        </Paper>
      ) : (
        <List>
          {reviewHistory.map((entry) => (
            <React.Fragment key={entry.id}>
              <Paper sx={{ p: 2, mb: 2 }}>
                <Typography variant="subtitle1" fontWeight="bold">
                  {entry.type === "figma"
                    ? "Figma Design"
                    : entry.type === "file"
                    ? "Uploaded Design"
                    : "Website"}
                </Typography>

                <Typography variant="body2" color="text.secondary">
                  {formatDate(entry.timestamp)}
                </Typography>

                <Typography variant="body2" sx={{ mt: 1 }}>
                  <strong>Source:</strong> {entry.name}
                </Typography>

                {entry.result && (
                  <Box sx={{ mt: 2 }}>
                    {entry.result.issues && entry.result.issues.length > 0 && (
                      <Box sx={{ mb: 2 }}>
                        <Typography variant="body2" fontWeight="bold">
                          Issues:
                        </Typography>
                        <List dense disablePadding>
                          {entry.result.issues.slice(0, 3).map((issue, idx) => (
                            <ListItem key={idx} sx={{ py: 0.5 }}>
                              • {issue}
                            </ListItem>
                          ))}
                          {entry.result.issues.length > 3 && (
                            <ListItem sx={{ py: 0.5 }}>
                              <Typography
                                variant="body2"
                                color="text.secondary"
                              >
                                +{entry.result.issues.length - 3} more issues
                              </Typography>
                            </ListItem>
                          )}
                        </List>
                      </Box>
                    )}

                    {entry.result.suggestions && (
                      <Box sx={{ mb: 2 }}>
                        <Typography variant="body2" fontWeight="bold">
                          Suggestions:
                        </Typography>
                        <Typography variant="body2">
                          {typeof entry.result.suggestions === "string"
                            ? entry.result.suggestions.length > 100
                              ? entry.result.suggestions.substring(0, 100) +
                                "..."
                              : entry.result.suggestions
                            : entry.result.suggestions.length > 0
                            ? `${entry.result.suggestions.length} suggestions available`
                            : "No suggestions available"}
                        </Typography>
                      </Box>
                    )}

                    <Button
                      variant="contained"
                      size="small"
                      sx={{ mt: 1 }}
                      onClick={() => downloadReport(entry)}
                      disabled={downloadingId === entry.id}
                    >
                      {downloadingId === entry.id ? (
                        <>
                          <CircularProgress size={16} sx={{ mr: 1 }} />
                          Downloading...
                        </>
                      ) : (
                        "Download Report"
                      )}
                    </Button>
                  </Box>
                )}
              </Paper>
              <Divider sx={{ mb: 2 }} />
            </React.Fragment>
          ))}
        </List>
      )}
    </Box>
  );
}

export default ReviewHistory;
