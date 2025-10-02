import React, { Component } from "react";
import { DesignProvider } from "./context";
import DesignReviewLayout from "./components/design-review";

// Error Boundary component
class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    console.error("Error caught by boundary:", error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div style={{ padding: "20px", textAlign: "center" }}>
          <h2>Something went wrong</h2>
          <p>We encountered an error while rendering the application.</p>
          <pre
            style={{
              textAlign: "left",
              backgroundColor: "#f5f5f5",
              padding: "10px",
              borderRadius: "4px",
              maxWidth: "500px",
              margin: "0 auto",
              overflow: "auto",
            }}
          >
            {this.state.error && this.state.error.toString()}
          </pre>
          <button
            onClick={() => window.location.reload()}
            style={{
              marginTop: "20px",
              padding: "8px 16px",
              backgroundColor: "#1976d2",
              color: "white",
              border: "none",
              borderRadius: "4px",
              cursor: "pointer",
            }}
          >
            Reload Page
          </button>
        </div>
      );
    }

    return this.props.children;
  }
}

function App() {
  return (
    <ErrorBoundary>
      <DesignProvider>
        <DesignReviewLayout />
      </DesignProvider>
    </ErrorBoundary>
  );
}

export default App;

// Now, tab number 2. in design-review.js

// In client side, design-review.js
//   - use topTabValue === 1
//   - the figma link should as follows:
//     - if public link and private link - ask for PAT token and then fetch the details - everything is mandatory
//     - fields should be like this:
//       - figma link
//       - some text stating PAT token is mandatory and we are not storing it anywhere.
//       - PAT token.
//       - button to submit.
//       - on submit, fetch the details.
//       - if error, show the error.
//       - if success, show the details.
//   - use analysis component to show the details.
//   - If private link and getting forbidden error. We cannot open it. Unless you are authorized with file.

// In server side, design-review.js
//   - If private link and getting forbidden error. We cannot open it. Unless you are authorized with file. - send this message to client for error handling.

// Output should be like this: {"ui_components": [], "text_elements": [{"text": "MICROSOFT", "confidence": 0.8040428980425536, "position": {"x1": 1611, "y1": 685, "x2": 2158, "y2": 785}, "estimated_font_size": 100}], "layout": {"alignment_score": 1, "spacing_score": 1, "hierarchy_score": 1, "aspect_ratio": 1.7777777777777777, "follows_rule_of_thirds": true}, "colors": {"dominant_colors": [{"color": [36.19157028198242, 32.324466705322266, 32.90204620361328], "percentage": 0.10098295235339506}, {"color": [238.92156982421875, 79.74616241455078, 81.56883239746094], "percentage": 0.023542148919753085}, {"color": [80.38961791992188, 127.88894653320312, 193.35157775878906], "percentage": 0.11258342978395061}, {"color": [115.79522705078125, 191.66123962402344, 64.50680541992188], "percentage": 0.22226658950617284}, {"color": [252.02825927734375, 243.15647888183594, 38.000972747802734], "percentage": 0.5406248794367284}], "color_metrics": {"avg_saturation": 176.47556447723767, "avg_brightness": 204.27192455150464, "color_temperature": 2.8808501219875096, "harmony_score": 0.8323333022852035}, "color_scheme": "complementary", "distribution": {"balanced": true, "contrast_level": 13.770336595406965}}, "accessibility": {"contrast_ratio": 3.130434782608696, "color_blindness_friendly": true, "text_readability": {"font_sizes": [100], "contrast_issues": [{"text": "MICROSOFT", "contrast_ratio": 2.3032581453634084, "position": {"x1": 1611, "y1": 685, "x2": 2158, "y2": 785}, "severity": "medium"}], "readability_score": 1}}, "suggestions": [], "dimensions": {"width": 3840, "height": 2160}, "overall_score": 0.6388269089042456}
