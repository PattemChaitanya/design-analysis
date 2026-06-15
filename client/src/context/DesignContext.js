import React, { createContext, useContext, useState } from "react";
import axios from "axios";

// Create the context
const DesignContext = createContext();

// Custom hook to use the design context
export const useDesign = () => {
  const context = useContext(DesignContext);
  if (!context) {
    throw new Error("useDesign must be used within a DesignProvider");
  }
  return context;
};

// Provider component
export const DesignProvider = ({ children }) => {
  // State for file uploads
  const [designFile, setDesignFile] = useState(null);

  // State for figma links
  const [figmaLink, setFigmaLink] = useState("");
  const [figmaFileKey, setFigmaFileKey] = useState("");
  const [isPrivateFigma, setIsPrivateFigma] = useState(false);
  const [accessToken, setAccessToken] = useState("");

  // State for website files
  const [htmlFile, setHtmlFile] = useState(null);
  const [cssFile, setCssFile] = useState(null);
  const [jsFile, setJsFile] = useState(null);
  const [websiteUrl, setWebsiteUrl] = useState("");

  // State for analysis results
  const [analysisResult, setAnalysisResult] = useState(null);
  const [imageUrl, setImageUrl] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  // State for review history
  const [reviewHistory, setReviewHistory] = useState([]);

  // Tab states
  const [topTabValue, setTopTabValue] = useState(0);
  const [bottomTabValue, setBottomTabValue] = useState(0);

  // Add these state variables near the other state variables
  const [isGeneratingReport, setIsGeneratingReport] = useState(false);
  const [reportUrl, setReportUrl] = useState(null);

  // API URLs
  const SERVER_URL = "http://localhost:5000/api";
  const AI_SERVICE_URL = "http://localhost:5000/api";

  // Parse Figma file key from link
  const parseFigmaLink = (link) => {
    try {
      // Check if the link is potentially a direct file key (not a URL)
      if (link && !link.includes("://") && /^[a-zA-Z0-9-]+$/.test(link)) {
        console.log("Direct file key detected:", link);
        return link;
      }

      // Otherwise, try to parse as URL
      const url = new URL(link);
      const pathname = url.pathname;
      console.log("Parsing Figma URL, pathname:", pathname);

      // Handle both /file/ and /design/ URLs
      let fileKey = "";
      if (pathname.includes("/file/")) {
        fileKey = pathname.split("/file/")[1]?.split("/")[0];
      } else if (pathname.includes("/design/")) {
        fileKey = pathname.split("/design/")[1]?.split("/")[0];
      }

      console.log("Extracted file key:", fileKey);

      // Validate file key format (should be alphanumeric with possible hyphens)
      if (fileKey && /^[a-zA-Z0-9-]+$/.test(fileKey)) {
        return fileKey;
      }
      return "";
    } catch (error) {
      console.error("Error parsing Figma link:", error);
      return "";
    }
  };

  // Handle Figma link change
  const handleFigmaLinkChange = (value) => {
    console.log("Figma link changed to:", value);
    setFigmaLink(value);

    if (!value) {
      setIsPrivateFigma(false);
      setFigmaFileKey("");
      setError(null);
      return;
    }

    // Check if the URL contains "private" or similar keywords to guess if it's private
    const isLikelyPrivate =
      value.includes("private") || value.includes("personal");
    console.log("Is likely private:", isLikelyPrivate);
    setIsPrivateFigma(isLikelyPrivate);

    const fileKey = parseFigmaLink(value);
    console.log("Parsed file key:", fileKey);

    if (!fileKey) {
      setError(
        "Invalid Figma link format. Please use a valid Figma design URL or file key."
      );
    } else {
      setError(null);
    }

    setFigmaFileKey(fileKey);
  };

  // Upload and analyze design file
  const uploadDesign = async () => {
    if (!designFile) {
      setError("Please select a design file");
      return;
    }

    setIsLoading(true);
    setError(null);
    // Reset previous results before new analysis
    setAnalysisResult(null);
    setImageUrl("");

    const formData = new FormData();
    formData.append("file", designFile);

    try {
      const response = await axios.post(
        `${SERVER_URL}/analyze/file`,
        formData,
        {
          headers: { "Content-Type": "multipart/form-data" },
        }
      );

      // Process response
      let result;
      if (response.data) {
        // Expect response format: { status: "success", data: {...} }
        if (response.data.status === "success" && response.data.data) {
          result = response.data.data;
        } else {
          // Fallback for other response formats
          result = response.data.data || response.data;
        }

        // If result is a string, try to parse it as JSON
        if (typeof result === "string") {
          try {
            result = JSON.parse(result);
          } catch (e) {
            setError("Failed to parse server response. Please try again.");
            return;
          }
        }
      } else {
        setError("No data received from server. Please try again.");
        return;
      }

      // Ensure we have a valid result
      if (!result) {
        setError("Server returned an empty response. Please try again.");
        return;
      }

      console.log("Analysis result:", result);
      setAnalysisResult(result);

      // Check for annotated image
      if (result.annotated_image) {
        setImageUrl(`${AI_SERVICE_URL}${result.annotated_image}`);
      }

      // Add to history
      setReviewHistory((prev) => [
        {
          id: Date.now(),
          type: "file",
          name: designFile.name,
          timestamp: new Date().toISOString(),
          result,
        },
        ...prev,
      ]);

      // Switch to results tab
      setBottomTabValue(0);
    } catch (error) {
      // Enhanced error reporting
      if (error.response) {
        setError(
          `Server error (${error.response.status}): ${
            error.response.data?.message || "Unknown error"
          }`
        );
      } else if (error.request) {
        setError(
          "Network issue: No response from server. Please check your connection."
        );
      } else {
        setError(`Error: ${error.message || "Unknown error"}`);
      }
    } finally {
      setIsLoading(false);
    }
  };

  // Analyze Figma design
  const analyzeFigmaDesign = async () => {
    console.log("Analyzing Figma design with key:", figmaFileKey);
    console.log(
      "Access token provided:",
      accessToken ? "Yes (token hidden)" : "No"
    );

    if (!figmaFileKey) {
      setError("Invalid Figma link or file key");
      return;
    }

    setIsLoading(true);
    setError(null);
    // Reset previous results before new analysis
    setAnalysisResult(null);
    setImageUrl("");

    try {
      // Send the PAT as a header (never in the URL/query) so it cannot leak
      // into server access logs or browser history.
      const response = await axios.get(`${SERVER_URL}/design/analyze/url`, {
        params: { figma_file_key: figmaFileKey },
        headers: accessToken ? { "access-token": accessToken } : {},
      });
      console.log("Received response:", response.status);

      // The Figma endpoint wraps results as { success, data, figma_metadata }.
      // Unwrap to the analysis payload and surface the file metadata under the
      // `file_info` shape the UI expects.
      const envelope = response.data;
      const result = envelope?.data || envelope;
      if (envelope?.figma_metadata && result && typeof result === "object") {
        result.file_info = envelope.figma_metadata;
      }
      console.log("Figma analysis result:", result);

      setAnalysisResult(result);

      if (result.annotated_image) {
        setImageUrl(`${AI_SERVICE_URL}${result.annotated_image}`);
      }

      // Add to history
      setReviewHistory((prev) => [
        {
          id: Date.now(),
          type: "figma",
          name: figmaLink,
          timestamp: new Date().toISOString(),
          result,
        },
        ...prev,
      ]);

      // Switch to results tab
      setBottomTabValue(0);
    } catch (error) {
      console.error("Figma analysis error:", error);

      // More detailed error reporting
      if (error.response) {
        // The request was made and the server responded with a status code
        // that falls out of the range of 2xx
        console.error("Server error details:", {
          status: error.response.status,
          data: error.response.data,
          headers: error.response.headers,
        });

        if (error.response.status === 403) {
          setError(
            "Access forbidden. This is likely a private Figma file and requires a valid personal access token."
          );
        } else if (error.response.status === 404) {
          setError("File not found. Please check your Figma link or file key.");
        } else {
          setError(
            `Server error (${error.response.status}): ${
              error.response.data?.message || "Unknown error"
            }`
          );
        }
      } else if (error.request) {
        // The request was made but no response was received
        console.error("Network error - no response received:", error.request);
        setError(
          "Network issue: No response from server. Please check your connection."
        );
      } else {
        // Something happened in setting up the request that triggered an Error
        console.error("Error setting up request:", error.message);
        setError(`Error: ${error.message || "Unknown error"}`);
      }
    } finally {
      setIsLoading(false);
    }
  };

  // Analyze website
  const analyzeWebsite = async () => {
    if (!htmlFile && !cssFile && !jsFile && !websiteUrl) {
      setError("Please upload at least one file or provide a website URL");
      return;
    }

    setIsLoading(true);
    setError(null);
    // Reset previous results before new analysis
    setAnalysisResult(null);
    setImageUrl("");

    const formData = new FormData();
    if (htmlFile) formData.append("html_file", htmlFile);
    if (cssFile) formData.append("css_file", cssFile);
    if (jsFile) formData.append("js_file", jsFile);
    if (websiteUrl) formData.append("url", websiteUrl);

    try {
      const response = await axios.post(
        `${SERVER_URL}/code/review-code`,
        formData,
        {
          headers: { "Content-Type": "multipart/form-data" },
        }
      );

      const result = response.data;
      console.log("Website analysis result:", result);

      if (!result.success) {
        // Handle validation errors
        if (result.missing_files) {
          setError(
            `Missing required files: ${result.missing_files.join(", ")}`
          );
          return;
        }
      }

      setAnalysisResult(result);

      // Add to history
      setReviewHistory((prev) => [
        {
          id: Date.now(),
          type: "website",
          name: websiteUrl || "Website Files",
          timestamp: new Date().toISOString(),
          result,
        },
        ...prev,
      ]);

      // Switch to results tab
      setBottomTabValue(0);
    } catch (error) {
      console.error("Website analysis error:", error);
      if (error.response?.data?.detail) {
        setError(error.response.data.detail);
      } else {
        setError("Failed to analyze website. Please check your files or URL.");
      }
    } finally {
      setIsLoading(false);
    }
  };

  // Reset analysis
  const resetAnalysis = () => {
    setAnalysisResult(null);
    setImageUrl("");
    setError(null);
  };

  // Clear history
  const clearHistory = () => {
    setReviewHistory([]);
  };

  // Tab handling
  const handleTopTabChange = (_, newValue) => {
    setTopTabValue(newValue);
    setError(null);
  };

  const handleBottomTabChange = (_, newValue) => {
    setBottomTabValue(newValue);
  };

  // Add this function with the other context functions
  const generateAnalysisReport = async () => {
    if (!analysisResult) return;

    setIsGeneratingReport(true);
    try {
      const response = await fetch(
        `${SERVER_URL}/design/download-report`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            analysis_data: JSON.stringify(analysisResult),
            file_name: `${
              analysisResult.file_info?.name || "design"
            }_analysis.pdf`,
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
      console.error("Error generating report:", error);
      setError(`Error generating report: ${error.message}`);
    } finally {
      setIsGeneratingReport(false);
    }
  };

  // Update the value object to include the new properties and methods
  const value = {
    // File states
    designFile,
    setDesignFile,
    figmaLink,
    setFigmaLink,
    figmaFileKey,
    setFigmaFileKey,
    isPrivateFigma,
    setIsPrivateFigma,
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
    setIsLoading,
    error,
    setError,
    isGeneratingReport,
    reportUrl,

    // Review history
    reviewHistory,
    setReviewHistory,

    // Tab states
    topTabValue,
    setTopTabValue,
    bottomTabValue,
    setBottomTabValue,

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
  };

  return (
    <DesignContext.Provider value={value}>{children}</DesignContext.Provider>
  );
};

export default DesignContext;
