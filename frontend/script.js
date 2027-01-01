const jobDescription = document.getElementById("jobDescription");
const resumeFiles = document.getElementById("resumeFiles");
const fileList = document.getElementById("fileList");
const analyzeBtn = document.getElementById("analyzeBtn");
const statusMessage = document.getElementById("statusMessage");
const resultsContainer = document.getElementById("resultsContainer");

const API_URL = "http://127.0.0.1:8000/resume/upload";

// Display selected filenames
resumeFiles.addEventListener("change", () => {
  fileList.innerHTML = "";

  const files = Array.from(resumeFiles.files);

  files.forEach((file) => {
    const p = document.createElement("p");

    p.textContent = `📄 ${file.name}`;

    fileList.appendChild(p);
  });
});

// Escape dynamic text before inserting it into HTML
function escapeHTML(value) {
  return String(value ?? "").replace(
    /[&<>"']/g,
    (char) =>
      ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
      })[char],
  );
}

// Display a list of skills or other items
function renderList(title, items) {
  if (!Array.isArray(items) || items.length === 0) {
    return "";
  }

  return `
        <div class="result-card">
            <h3>${escapeHTML(title)}</h3>
            <ul>
                ${items.map((item) => `<li>${escapeHTML(item)}</li>`).join("")}
            </ul>
        </div>
    `;
}

// Display single candidate analysis
function renderAnalysis(candidate) {
  const analysis = candidate.analysis;

  return `
        <div class="result-card">

            <h2>${escapeHTML(analysis.candidate_name || candidate.filename)}</h2>

            <p>Resume: ${escapeHTML(candidate.filename)}</p>

            <h3>Match Score</h3>

            <div class="score">
                ${analysis.match_score ?? "N/A"}%
            </div>

            ${
              analysis.match_summary
                ? `<p>${escapeHTML(analysis.match_summary)}</p>`
                : ""
            }

            ${renderList("Extracted Skills", analysis.skills)}
            ${renderList("Matched Skills", analysis.matched_skills)}
            ${renderList("Missing Skills", analysis.missing_skills)}
            ${renderList("Strengths", analysis.strengths)}
            ${renderList("Weaknesses", analysis.weaknesses)}
            ${renderList("Recommendations", analysis.recommendations)}

        </div>
    `;
}

// Display single resume response
function renderSingleResult(data) {
  resultsContainer.innerHTML = `
        <h2>Resume Analysis</h2>
        ${renderAnalysis(data)}
    `;
}

// Display bulk resume response
function renderBulkResult(data) {
  const shortlisted = data.shortlisted_candidates || [];
  const others = data.other_candidates || [];
  const failed = data.failed_resumes || [];

  let html = `

        <div class="result-card">
            <h2>Bulk Screening Summary</h2>

            <p>Total Resumes: ${data.total_resumes}</p>
            <p>Analyzed: ${data.analyzed_count}</p>
            <p>Shortlisted: ${data.shortlisted_count}</p>
            <p>Failed: ${failed.length}</p>
        </div>

        <h2>Shortlisted Candidates</h2>

    `;

  shortlisted.forEach((candidate) => {
    html += `
            <div class="result-card">

                <h3>Rank #${candidate.rank}</h3>

                ${renderAnalysis(candidate)}

            </div>
        `;
  });

  html += `<h2>Other Candidates</h2>`;

  others.forEach((candidate) => {
    html += renderAnalysis(candidate);
  });

  if (failed.length > 0) {
    html += `
            <div class="result-card">
                <h2>Failed Resumes</h2>

                <ul>
                    ${failed
                      .map(
                        (item) => `
                        <li>
                            ${escapeHTML(item.filename)} -
                            ${escapeHTML(item.reason)}
                        </li>
                    `,
                      )
                      .join("")}
                </ul>
            </div>
        `;
  }

  resultsContainer.innerHTML = html;
}

// Analyze resumes
analyzeBtn.addEventListener("click", async () => {
  const jd = jobDescription.value.trim();
  const files = Array.from(resumeFiles.files);

  if (!jd) {
    statusMessage.textContent = "Please enter a job description.";
    return;
  }

  if (files.length === 0) {
    statusMessage.textContent = "Please upload at least one resume.";
    return;
  }

  const formData = new FormData();

  formData.append("job_description", jd);

  files.forEach((file) => {
    formData.append("files", file);
  });

  try {
    analyzeBtn.disabled = true;

    statusMessage.textContent = "Analyzing resumes... Please wait.";

    resultsContainer.innerHTML = "";

    const response = await fetch(API_URL, {
      method: "POST",
      body: formData,
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Resume analysis failed.");
    }

    statusMessage.textContent = "Analysis completed successfully!";

    if (data.mode === "single_analysis") {
      renderSingleResult(data);
    } else if (data.mode === "bulk_screening") {
      renderBulkResult(data);
    }
  } catch (error) {
    statusMessage.textContent = error.message;
  } finally {
    analyzeBtn.disabled = false;
  }
});
