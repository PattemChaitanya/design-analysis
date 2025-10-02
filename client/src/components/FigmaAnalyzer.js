import React, { useState, useEffect, useRef } from "react";
import { figmaService } from "../services/figma-service";
import TextField from "@mui/material/TextField";
import Button from "@mui/material/Button";
import Typography from "@mui/material/Typography";
import Box from "@mui/material/Box";
import Alert from "@mui/material/Alert";
import CircularProgress from "@mui/material/CircularProgress";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogContentText from "@mui/material/DialogContentText";
import DialogTitle from "@mui/material/DialogTitle";

export const FigmaAnalyzer = () => {
  const [figmaInput, setFigmaInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [results, setResults] = useState(null);
  const [showTokenInput, setShowTokenInput] = useState(false);
  const [isGeneratingReport, setIsGeneratingReport] = useState(false);
  const [reportUrl, setReportUrl] = useState(null);
  const [patToken, setPatToken] = useState("");

  // Using a ref to store the token and resolve function when needed for error flow
  const tokenDialogRef = useRef({
    token: "",
    resolve: null,
    isPrivateFile: false,
  });

  const handleAnalyze = async () => {
    if (!figmaInput) return;

    // Always require PAT token
    if (!patToken) {
      await requestPatToken(false);
      return;
    }

    setLoading(true);
    setError(null);
    setResults(null);
    setReportUrl(null);

    try {
      // Use PAT token for all requests
      const results = await figmaService.analyzeDesign(figmaInput, patToken);
      setResults(results);
    } catch (error) {
      console.error("Analysis error:", error);

      // If 403 error, show private file message and request token again
      if (error.status === 403) {
        await requestPatToken(true);
      } else {
        setError(error.message);
      }
    } finally {
      setLoading(false);
    }
  };

  // Request PAT token with info about whether it's for a private file
  const requestPatToken = async (isPrivateFile) => {
    return new Promise((resolve) => {
      tokenDialogRef.current.resolve = resolve;
      tokenDialogRef.current.isPrivateFile = isPrivateFile;
      setShowTokenInput(true);
    });
  };

  // Handle dialog submission
  const handleTokenSubmit = () => {
    const { resolve } = tokenDialogRef.current;
    setPatToken(tokenDialogRef.current.token);
    if (resolve) {
      resolve(tokenDialogRef.current.token);
      setShowTokenInput(false);
      tokenDialogRef.current.resolve = null;
    }
  };

  // Handle dialog cancellation
  const handleTokenCancel = () => {
    if (tokenDialogRef.current.resolve) {
      tokenDialogRef.current.resolve(null);
      setShowTokenInput(false);
      tokenDialogRef.current.resolve = null;
    }
  };

  // Update token in ref when input changes
  const handleTokenInputChange = (e) => {
    tokenDialogRef.current.token = e.target.value;
  };

  const handleGenerateReport = async () => {
    if (!results) return;

    setIsGeneratingReport(true);
    try {
      const response = await fetch(
        `${
          process.env.REACT_APP_API_BASE_URL || "http://localhost:5000/api"
        }/download-report`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            analysis_data: JSON.stringify(results),
            file_name: `${results.file_info?.name || "design"}_analysis.pdf`,
          }),
        }
      );

      if (!response.ok) {
        throw new Error("Failed to generate report");
      }

      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      setReportUrl(url);
    } catch (error) {
      setError(`Error generating report: ${error.message}`);
    } finally {
      setIsGeneratingReport(false);
    }
  };

  return (
    <Box sx={{ p: 3, maxWidth: "800px", mx: "auto" }}>
      <Typography variant="h5" fontWeight="bold" sx={{ mb: 3 }}>
        Figma Design Analyzer
      </Typography>

      {/* Input form */}
      <Box
        sx={{ bgcolor: "white", p: 3, borderRadius: 2, boxShadow: 1, mb: 3 }}
      >
        <Typography variant="subtitle1">Figma URL or File Key</Typography>
        <TextField
          fullWidth
          value={figmaInput}
          onChange={(e) => setFigmaInput(e.target.value)}
          placeholder="https://www.figma.com/file/abcdef123456/Design"
          sx={{ mt: 1, mb: 2 }}
          helperText="You can paste the full Figma URL from your web browser or just the file key."
        />

        {/* PAT Token field */}
        <Typography variant="subtitle1">
          Figma Personal Access Token (PAT) *
        </Typography>
        <TextField
          fullWidth
          type="password"
          value={patToken}
          onChange={(e) => setPatToken(e.target.value)}
          placeholder="Enter your Figma Personal Access Token"
          sx={{ mt: 1 }}
          required
          helperText={
            <span>
              Required for accessing all Figma designs, including public files.
              Generate a token in your{" "}
              <a
                href="https://www.figma.com/developers/api#access-tokens"
                target="_blank"
                rel="noopener noreferrer"
                style={{ color: "#1976d2", textDecoration: "none" }}
              >
                Figma account settings
              </a>
            </span>
          }
        />

        <Box sx={{ mt: 3, display: "flex", gap: 1, alignItems: "center" }}>
          <Button
            variant="contained"
            onClick={handleAnalyze}
            disabled={loading || !figmaInput || !patToken}
            sx={{ flex: 1 }}
          >
            {loading ? (
              <>
                <CircularProgress size={20} sx={{ mr: 1 }} />
                Analyzing...
              </>
            ) : (
              "Analyze Design"
            )}
          </Button>
          {figmaInput && (
            <Button
              variant="outlined"
              color="secondary"
              onClick={() => setFigmaInput("")}
            >
              Clear
            </Button>
          )}
        </Box>
      </Box>

      {/* Token dialog for private files */}
      <Dialog open={showTokenInput} onClose={handleTokenCancel}>
        <DialogTitle>
          {tokenDialogRef.current.isPrivateFile
            ? "Private Figma File Access"
            : "Figma Access Token Required"}
        </DialogTitle>
        <DialogContent>
          <DialogContentText sx={{ mb: 2 }}>
            {tokenDialogRef.current.isPrivateFile
              ? "This is a private Figma file that requires a Personal Access Token (PAT). Only users with access to this project can view it."
              : "A Personal Access Token (PAT) is required to access all Figma designs, even public ones."}
          </DialogContentText>
          <TextField
            fullWidth
            type="password"
            defaultValue={patToken}
            onChange={handleTokenInputChange}
            placeholder="Enter Figma access token"
            autoFocus
            onKeyDown={(e) => e.key === "Enter" && handleTokenSubmit()}
          />
          <DialogContentText variant="caption" sx={{ mt: 2 }}>
            Generate a token in your{" "}
            <a
              href="https://www.figma.com/developers/api#access-tokens"
              target="_blank"
              rel="noopener noreferrer"
              style={{ color: "#1976d2", textDecoration: "none" }}
            >
              Figma account settings
            </a>
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={handleTokenCancel} color="inherit">
            Cancel
          </Button>
          <Button onClick={handleTokenSubmit} variant="contained">
            Submit
          </Button>
        </DialogActions>
      </Dialog>

      {/* Error Display */}
      {error && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
      )}

      {/* Results Display */}
      {results && (
        <Box sx={{ bgcolor: "white", p: 3, borderRadius: 2, boxShadow: 1 }}>
          <Box
            sx={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              mb: 2,
            }}
          >
            <Typography variant="h6" fontWeight="semibold">
              Analysis Results
            </Typography>
            <Button
              onClick={handleGenerateReport}
              disabled={isGeneratingReport}
              variant="contained"
              color="success"
              startIcon={
                isGeneratingReport ? (
                  <CircularProgress size={20} color="inherit" />
                ) : null
              }
            >
              {isGeneratingReport ? "Generating..." : "Generate PDF Report"}
            </Button>
          </Box>

          {reportUrl && (
            <Alert
              severity="success"
              sx={{ mb: 2 }}
              action={
                <Button
                  color="inherit"
                  size="small"
                  href={reportUrl}
                  download={`${
                    results.file_info?.name || "design"
                  }_analysis.pdf`}
                >
                  Download PDF
                </Button>
              }
            >
              Report generated successfully!
            </Alert>
          )}

          <Box sx={{ mt: 3 }}>
            <Typography variant="subtitle1" fontWeight="bold" sx={{ mb: 1 }}>
              File Information
            </Typography>
            <Box sx={{ bgcolor: "grey.50", p: 2, borderRadius: 1, mb: 3 }}>
              <Typography>
                <span style={{ fontWeight: 500 }}>Name:</span>{" "}
                {results.file_info?.name || "Untitled"}
              </Typography>
              <Typography>
                <span style={{ fontWeight: 500 }}>Last Modified:</span>{" "}
                {results.file_info?.lastModified || "Unknown"}
              </Typography>
            </Box>

            <Typography variant="subtitle1" fontWeight="bold" sx={{ mb: 1 }}>
              Analysis Details
            </Typography>
            <Box
              sx={{
                bgcolor: "grey.50",
                p: 2,
                borderRadius: 1,
                maxHeight: "400px",
                overflow: "auto",
              }}
            >
              <pre style={{ whiteSpace: "pre-wrap", fontSize: "0.875rem" }}>
                {JSON.stringify(results, null, 2)}
              </pre>
            </Box>
          </Box>
        </Box>
      )}
    </Box>
  );
};
