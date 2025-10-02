import axios from "axios";

const API_BASE_URL =
  process.env.REACT_APP_API_BASE_URL || "http://localhost:5000/api";

class FigmaService {
  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      timeout: 30000,
    });
  }

  /**
   * Analyze a Figma design with automatic handling of private files
   * @param {string} figmaInput - The Figma URL or file key
   * @param {string} accessToken - Optional access token for private files
   * @returns {Promise<Object>} Analysis results
   */
  async analyzeDesign(figmaInput, accessToken = null) {
    try {
      // Make the API request with token if provided
      const response = await this.makeAnalysisRequest(figmaInput, accessToken);
      return response.data;
    } catch (error) {
      // Enhance the error with status code for easier handling upstream
      const enhancedError = new Error(this.getErrorMessage(error));
      enhancedError.status = error.response?.status;
      enhancedError.originalError = error;
      throw enhancedError;
    }
  }

  /**
   * Make the actual analysis request
   * @private
   */
  async makeAnalysisRequest(figmaInput, accessToken = null) {
    const headers = {};
    if (accessToken) {
      // Try all possible header formats
      headers["access-token"] = accessToken;
      headers["access_token"] = accessToken;
      headers["x-access-token"] = accessToken;
    }

    return await this.client.get("/analyze/url", {
      params: { figma_file_key: figmaInput },
      headers,
    });
  }

  /**
   * Get a user-friendly error message
   * @private
   */
  getErrorMessage(error) {
    if (error.response) {
      // Server responded with error
      const errorDetail = error.response.data?.detail;

      // Handle structured error responses
      if (typeof errorDetail === "object") {
        return errorDetail.message || "Server error";
      }

      // Handle simple string error responses
      return errorDetail || error.response.data?.message || "Server error";
    }
    if (error.request) {
      // Request made but no response
      return "No response from server";
    }
    // Something else went wrong
    return error.message || "Unknown error";
  }
}

export const figmaService = new FigmaService();
