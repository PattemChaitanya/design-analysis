import React, { useState } from "react";
import {
  Box,
  Tabs,
  Tab,
  TextField,
  Button,
  Typography,
  Paper,
  Divider,
  CircularProgress,
  Alert,
} from "@mui/material";
import { useDesign } from "../context";
import ReviewHistory from "./review-history";

function AnalysisResults({ analysisResult, imageUrl }) {
  const [isDownloading, setIsDownloading] = useState(false);

  if (!analysisResult) {
    return (
      <Paper sx={{ padding: 2, mt: 1 }}>
        <Typography variant="body1" textAlign="center">
          Upload or enter a design to see results here.
        </Typography>
      </Paper>
    );
  }

  // Ensure we're working with an object
  const result =
    typeof analysisResult === "string"
      ? JSON.parse(analysisResult)
      : analysisResult;

  // Handle download report
  const handleDownloadReport = async () => {
    if (!result) return;

    setIsDownloading(true);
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
            analysis_data: JSON.stringify(result),
            file_name: "design_analysis_report.pdf",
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
      link.setAttribute("download", "design_analysis_report.pdf");
      document.body.appendChild(link);
      link.click();

      // Clean up
      window.URL.revokeObjectURL(url);
      document.body.removeChild(link);
    } catch (err) {
      console.error("Error downloading report:", err);
    } finally {
      setIsDownloading(false);
    }
  };

  return (
    <Box>
      {/* Display analyzed image if available */}
      {imageUrl && (
        <Box sx={{ mt: 2, mb: 4 }}>
          <Typography variant="h6">Analyzed Design</Typography>
          <Paper sx={{ padding: 2, mt: 1 }}>
            <img
              src={imageUrl}
              alt="Analyzed Design"
              style={{ maxWidth: "100%" }}
            />
          </Paper>
        </Box>
      )}

      {/* Download Report Button */}
      <Box
        sx={{
          display: "flex",
          justifyContent: "flex-end",
          mt: 2,
          mb: 2,
        }}
      >
        <Button
          variant="contained"
          color="primary"
          onClick={handleDownloadReport}
          disabled={isDownloading}
        >
          {isDownloading ? (
            <>
              <CircularProgress size={20} sx={{ mr: 1 }} />
              Downloading...
            </>
          ) : (
            "Download Report"
          )}
        </Button>
      </Box>

      {/* Text Elements */}
      {analysisResult.text_elements &&
        analysisResult.text_elements.length > 0 && (
          <Box sx={{ mt: 2 }}>
            <Typography variant="h6">Text Elements</Typography>
            <Paper sx={{ padding: 2, mt: 1 }}>
              <Box sx={{ display: "flex", flexDirection: "column", gap: 2 }}>
                {analysisResult.text_elements.map((element, index) => (
                  <Box key={index}>
                    <Typography variant="h6">
                      <Typography component="span" variant="body2">
                        Text:{" "}
                      </Typography>
                      {element.content || element.text || "Text Element"}
                    </Typography>
                    {element?.font?.length > 0 && (
                      <Typography variant="body2">
                        Font: {element.font || "Not specified"}
                      </Typography>
                    )}
                    <Typography variant="body2">
                      Size:{" "}
                      {element.size ||
                        element.estimated_font_size ||
                        "Not specified"}
                    </Typography>
                  </Box>
                ))}
              </Box>
            </Paper>
          </Box>
        )}

      {/* Color Analysis */}
      {result.colors && (
        <Box sx={{ mt: 2 }}>
          <Typography variant="h6">Color Analysis</Typography>
          <Paper sx={{ padding: 2, mt: 1 }}>
            {Array.isArray(result.colors) ? (
              <Box sx={{ display: "flex", gap: 2, flexWrap: "wrap" }}>
                {result.colors.map((color, index) => (
                  <Box
                    key={index}
                    sx={{
                      display: "flex",
                      flexDirection: "column",
                      alignItems: "center",
                    }}
                  >
                    <Box
                      sx={{
                        width: 50,
                        height: 50,
                        bgcolor: color.hex || color,
                        borderRadius: 1,
                        border: "1px solid rgba(0,0,0,0.1)",
                      }}
                    />
                    <Typography variant="caption">
                      {color.hex || color}
                    </Typography>
                    {color.usage && (
                      <Typography variant="caption">{color.usage}</Typography>
                    )}
                  </Box>
                ))}
              </Box>
            ) : result.colors.dominant_colors ? (
              <Box>
                <Typography variant="subtitle2" sx={{ mb: 1 }}>
                  Dominant Colors
                </Typography>
                <Box sx={{ display: "flex", gap: 2, flexWrap: "wrap" }}>
                  {result.colors.dominant_colors.map((color, index) => {
                    const rgbColor = color.color
                      ? `rgb(${Math.round(color.color[0])}, ${Math.round(
                          color.color[1]
                        )}, ${Math.round(color.color[2])})`
                      : color.hex;
                    return (
                      <Box
                        key={index}
                        sx={{
                          display: "flex",
                          flexDirection: "column",
                          alignItems: "center",
                        }}
                      >
                        <Box
                          sx={{
                            width: 50,
                            height: 50,
                            bgcolor: rgbColor,
                            borderRadius: 1,
                            border: "1px solid rgba(0,0,0,0.1)",
                          }}
                        />
                        <Typography variant="caption">
                          {color.percentage
                            ? `${Math.round(color.percentage * 100)}%`
                            : ""}
                        </Typography>
                      </Box>
                    );
                  })}
                </Box>
              </Box>
            ) : (
              <Typography variant="body1">
                Color analysis information not available in a recognized format.
              </Typography>
            )}
          </Paper>
        </Box>
      )}

      {/* Layout Analysis */}
      {result.layout && (
        <Box sx={{ mt: 2 }}>
          <Typography variant="h6">Layout Analysis</Typography>
          <Paper sx={{ padding: 2, mt: 1 }}>
            {result.layout.description ? (
              <Typography variant="body1">
                {result.layout.description}
              </Typography>
            ) : (
              <Box>
                {result.layout.alignment_score && (
                  <Typography variant="body2">
                    Alignment Score:{" "}
                    {Math.round(result.layout.alignment_score * 100)}%
                  </Typography>
                )}
                {result.layout.spacing_score && (
                  <Typography variant="body2">
                    Spacing Score:{" "}
                    {Math.round(result.layout.spacing_score * 100)}%
                  </Typography>
                )}
                {result.layout.hierarchy_score && (
                  <Typography variant="body2">
                    Hierarchy Score:{" "}
                    {Math.round(result.layout.hierarchy_score * 100)}%
                  </Typography>
                )}
                {result.layout.aspect_ratio && (
                  <Typography variant="body2">
                    Aspect Ratio: {result.layout.aspect_ratio.toFixed(2)}
                  </Typography>
                )}
              </Box>
            )}
          </Paper>
        </Box>
      )}

      {/* Issues */}
      {result.issues && result.issues.length > 0 && (
        <Box sx={{ mt: 2 }}>
          <Typography variant="h6">Identified Issues</Typography>
          <Paper sx={{ padding: 2, mt: 1 }}>
            <ul>
              {result.issues.map((issue, index) => (
                <li key={index}>{issue}</li>
              ))}
            </ul>
          </Paper>
        </Box>
      )}

      {/* Accessibility Analysis */}
      {result.accessibility && (
        <Box sx={{ mt: 2 }}>
          <Typography variant="h6">Accessibility Analysis</Typography>
          <Paper sx={{ padding: 2, mt: 1 }}>
            {result.accessibility.description ? (
              <>
                <Typography variant="body1">
                  {result.accessibility.description}
                </Typography>
                {result.accessibility.issues &&
                  result.accessibility.issues.length > 0 && (
                    <ul>
                      {result.accessibility.issues.map((issue, index) => (
                        <li key={index}>{issue}</li>
                      ))}
                    </ul>
                  )}
              </>
            ) : (
              <Box>
                {result.accessibility.contrast_ratio && (
                  <Typography variant="body2">
                    Contrast Ratio:{" "}
                    {result.accessibility.contrast_ratio.toFixed(2)}
                    {result.accessibility.contrast_ratio < 3 && (
                      <Typography component="span" color="error">
                        {" "}
                        (Insufficient)
                      </Typography>
                    )}
                  </Typography>
                )}
                {typeof result.accessibility.color_blindness_friendly !==
                  "undefined" && (
                  <Typography variant="body2" sx={{ mt: 1 }}>
                    Color Blindness Friendly:{" "}
                    {result.accessibility.color_blindness_friendly
                      ? "Yes"
                      : "No"}
                  </Typography>
                )}
              </Box>
            )}
          </Paper>
        </Box>
      )}

      {/* Dimensions */}
      {result.dimensions && (
        <Box sx={{ mt: 2 }}>
          <Typography variant="h6">Dimensions</Typography>
          <Paper sx={{ padding: 2, mt: 1 }}>
            <Typography variant="body1">
              {result.dimensions.width}px × {result.dimensions.height}px
            </Typography>
          </Paper>
        </Box>
      )}

      {/* Overall Score */}
      {result.overall_score && (
        <Box sx={{ mt: 2 }}>
          <Typography variant="h6">Overall Design Score</Typography>
          <Paper sx={{ padding: 2, mt: 1 }}>
            <Box sx={{ display: "flex", alignItems: "center" }}>
              <CircularProgress
                variant="determinate"
                value={result.overall_score * 100}
                size={60}
                sx={{ mr: 2 }}
                color={
                  result.overall_score > 0.7
                    ? "success"
                    : result.overall_score > 0.4
                    ? "warning"
                    : "error"
                }
              />
              <Typography variant="h4">
                {Math.round(result.overall_score * 100)}%
              </Typography>
            </Box>
          </Paper>
        </Box>
      )}

      {/* Suggestions */}
      {result.suggestions && (
        <Box sx={{ mt: 2 }}>
          <Typography variant="h6">Suggestions</Typography>
          <Paper sx={{ padding: 2, mt: 1 }}>
            {Array.isArray(result.suggestions) &&
            result.suggestions.length > 0 ? (
              <ul>
                {result.suggestions.map((suggestion, index) => (
                  <li key={index}>
                    {typeof suggestion === "string" ? (
                      suggestion
                    ) : (
                      <>
                        <strong>
                          {suggestion.issue || suggestion.suggestion}
                        </strong>
                        {suggestion.priority
                          ? ` (${suggestion.priority} priority)`
                          : ""}
                        {suggestion.suggestion &&
                        suggestion.suggestion !== suggestion.issue
                          ? `: ${suggestion.suggestion}`
                          : ""}
                        {Array.isArray(suggestion.specific_actions) &&
                          suggestion.specific_actions.length > 0 && (
                            <ul>
                              {suggestion.specific_actions.map((action, i) => (
                                <li key={i}>{action}</li>
                              ))}
                            </ul>
                          )}
                      </>
                    )}
                  </li>
                ))}
              </ul>
            ) : typeof result.suggestions === "string" ? (
              <Typography variant="body1">{result.suggestions}</Typography>
            ) : (
              <Typography variant="body1">
                No suggestions available. The design looks good!
              </Typography>
            )}
          </Paper>
        </Box>
      )}
    </Box>
  );
}

export default function DesignReviewLayout() {
  const {
    // Tab states
    topTabValue,
    setTopTabValue,
    bottomTabValue,
    setBottomTabValue,

    // File states
    designFile,
    setDesignFile,
    figmaLink,
    setFigmaLink,
    figmaFileKey,
    setFigmaFileKey,
    isPrivateFigma,
    accessToken,
    setAccessToken,
    htmlFile,
    setHtmlFile,
    cssFile,
    setCssFile,
    jsFile,
    setJsFile,
    websiteUrl,
    setWebsiteUrl,

    // Analysis states
    analysisResult,
    setAnalysisResult,
    imageUrl,
    setImageUrl,
    isLoading,
    error,
    setError,
    isGeneratingReport,
    reportUrl,

    // Review history
    reviewHistory,
    setReviewHistory,

    // Methods
    uploadDesign,
    analyzeFigmaDesign,
    analyzeWebsite,
    handleFigmaLinkChange,
    resetAnalysis,
    clearHistory,
    handleTopTabChange,
    handleBottomTabChange,
    generateAnalysisReport,
  } = useDesign();

  return (
    <Box
      sx={{
        height: "100vh",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
      }}
    >
      {/* Top Section Tabs */}
      <Box
        sx={{
          flex: "0 0 auto",
          width: { xs: "100%", sm: "789px" },
          maxWidth: "100%",
          padding: 2,
        }}
      >
        <Typography
          variant="h5"
          fontWeight="bold"
          sx={{ mb: 2, textAlign: "center" }}
        >
          AI-Powered Design Review
        </Typography>

        <Tabs
          value={topTabValue}
          onChange={handleTopTabChange}
          sx={{ mb: 2 }}
          centered
        >
          <Tab label="Upload File" />
          <Tab label="Figma Link" />
          <Tab label="Website Files" />
        </Tabs>

        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}

        {topTabValue === 0 && (
          <Paper variant="outlined" sx={{ padding: 2 }}>
            <Typography variant="subtitle1">Upload Design File</Typography>
            <Button variant="contained" component="label" sx={{ mt: 1, mr: 2 }}>
              Upload File
              <input
                type="file"
                hidden
                onChange={(e) => setDesignFile(e.target.files[0])}
              />
            </Button>
            {designFile && (
              <Typography variant="body2" sx={{ mt: 1 }}>
                Selected: {designFile.name}
                <Typography
                  component="span"
                  variant="caption"
                  color="error"
                  onClick={() => setDesignFile(null)}
                  sx={{ cursor: "pointer" }}
                >
                  {" "}
                  (remove)
                </Typography>
              </Typography>
            )}
            <Button
              variant="contained"
              color="primary"
              sx={{ mt: 2 }}
              onClick={uploadDesign}
              disabled={!designFile || isLoading}
            >
              {isLoading ? <CircularProgress size={24} /> : "Analyze Design"}
            </Button>
          </Paper>
        )}

        {topTabValue === 1 && (
          <Paper variant="outlined" sx={{ padding: 2 }}>
            <Typography variant="subtitle1">
              Enter Figma Link or File Key
            </Typography>
            <TextField
              fullWidth
              value={figmaLink}
              onChange={(e) => handleFigmaLinkChange(e.target.value)}
              sx={{ mt: 1 }}
              placeholder="https://www.figma.com/file/XXXXXXXXX/Design or just the file key"
              error={Boolean(error)}
              helperText={
                error ||
                "You can enter a full Figma URL or just the file key (e.g., abcdef123456)"
              }
            />
            <Typography
              variant="subtitle2"
              sx={{ mt: 2, color: "text.secondary" }}
            >
              Figma Personal Access Token (PAT) is required for accessing all
              Figma designs, including public files. We do not store your token
              anywhere.
            </Typography>
            <TextField
              fullWidth
              label="Access Token"
              type="password"
              value={accessToken}
              onChange={(e) => setAccessToken(e.target.value)}
              placeholder="Enter your Figma access token"
              sx={{ mt: 1 }}
              helperText={
                <span>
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
            <Box sx={{ mt: 2, display: "flex", gap: 1, alignItems: "center" }}>
              <Button
                variant="contained"
                onClick={analyzeFigmaDesign}
                disabled={!figmaLink || !accessToken || isLoading}
                sx={{ flex: 1 }}
              >
                {isLoading ? (
                  <>
                    <CircularProgress size={20} sx={{ mr: 1 }} />
                    Analyzing...
                  </>
                ) : (
                  "Analyze Design"
                )}
              </Button>
              {figmaLink && (
                <Button
                  variant="outlined"
                  color="secondary"
                  onClick={() => handleFigmaLinkChange("")}
                >
                  Clear
                </Button>
              )}
            </Box>

            {/* Results Display */}
            {analysisResult && (
              <Box sx={{ mt: 3 }}>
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
                    onClick={generateAnalysisReport}
                    disabled={isGeneratingReport}
                    variant="contained"
                    color="success"
                    startIcon={
                      isGeneratingReport ? (
                        <CircularProgress size={20} color="inherit" />
                      ) : null
                    }
                  >
                    {isGeneratingReport
                      ? "Generating..."
                      : "Generate PDF Report"}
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
                          analysisResult.file_info?.name || "design"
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
                  <Typography
                    variant="subtitle1"
                    fontWeight="bold"
                    sx={{ mb: 1 }}
                  >
                    File Information
                  </Typography>
                  <Box
                    sx={{ bgcolor: "grey.50", p: 2, borderRadius: 1, mb: 3 }}
                  >
                    <Typography>
                      <span style={{ fontWeight: 500 }}>Name:</span>{" "}
                      {analysisResult.file_info?.name || "Untitled"}
                    </Typography>
                    <Typography>
                      <span style={{ fontWeight: 500 }}>Last Modified:</span>{" "}
                      {analysisResult.file_info?.lastModified || "Unknown"}
                    </Typography>
                  </Box>

                  <Typography
                    variant="subtitle1"
                    fontWeight="bold"
                    sx={{ mb: 1 }}
                  >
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
                    <pre
                      style={{ whiteSpace: "pre-wrap", fontSize: "0.875rem" }}
                    >
                      {JSON.stringify(analysisResult, null, 2)}
                    </pre>
                  </Box>
                </Box>
              </Box>
            )}
          </Paper>
        )}

        {topTabValue === 2 && (
          <Paper variant="outlined" sx={{ padding: 2 }}>
            <Typography variant="subtitle1">Upload Website Files</Typography>
            <Box sx={{ display: "flex", gap: 1, mt: 1, flexWrap: "wrap" }}>
              <Button variant="outlined" component="label">
                Upload HTML
                <input
                  type="file"
                  hidden
                  accept=".html,.htm"
                  onChange={(e) => setHtmlFile(e.target.files[0])}
                />
              </Button>
              <Button variant="outlined" component="label">
                Upload CSS
                <input
                  type="file"
                  hidden
                  accept=".css"
                  onChange={(e) => setCssFile(e.target.files[0])}
                />
              </Button>
              <Button variant="outlined" component="label">
                Upload JS
                <input
                  type="file"
                  hidden
                  accept=".js"
                  onChange={(e) => setJsFile(e.target.files[0])}
                />
              </Button>
            </Box>

            {(htmlFile || cssFile || jsFile) && (
              <Box sx={{ mt: 1 }}>
                {htmlFile && (
                  <Typography variant="body2">HTML: {htmlFile.name}</Typography>
                )}
                {cssFile && (
                  <Typography variant="body2">CSS: {cssFile.name}</Typography>
                )}
                {jsFile && (
                  <Typography variant="body2">JS: {jsFile.name}</Typography>
                )}
              </Box>
            )}

            <TextField
              fullWidth
              label="Website URL (Optional)"
              sx={{ mt: 1 }}
              value={websiteUrl}
              onChange={(e) => setWebsiteUrl(e.target.value)}
              placeholder="https://example.com"
            />
            <Button
              variant="contained"
              sx={{ mt: 1 }}
              onClick={analyzeWebsite}
              disabled={
                (!htmlFile && !cssFile && !jsFile && !websiteUrl) || isLoading
              }
            >
              {isLoading ? <CircularProgress size={24} /> : "Review Code"}
            </Button>
          </Paper>
        )}
      </Box>

      <Divider sx={{ width: "100%" }} />

      {/* Bottom Section Tabs */}
      <Box
        sx={{
          flex: 1,
          width: { xs: "100%", sm: "931px" },
          maxWidth: "100%",
          padding: 2,
          overflow: "auto",
        }}
      >
        <Tabs
          value={bottomTabValue}
          onChange={handleBottomTabChange}
          sx={{ mb: 2 }}
          centered
        >
          <Tab label="Results" />
          <Tab label="History" />
        </Tabs>

        {bottomTabValue === 0 && (
          <Box>
            {isLoading ? (
              <Box sx={{ display: "flex", justifyContent: "center", mt: 4 }}>
                <CircularProgress />
              </Box>
            ) : (
              <AnalysisResults
                analysisResult={analysisResult}
                imageUrl={imageUrl}
              />
            )}
          </Box>
        )}

        {bottomTabValue === 1 && (
          <Box>
            <ReviewHistory />
          </Box>
        )}
      </Box>
    </Box>
  );
}
