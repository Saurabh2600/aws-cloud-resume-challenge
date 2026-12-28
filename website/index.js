// Role rotation in the page heading
const roles = ["Cloud Engineer", "Cloud Architect", "DevOps Engineer"];
const roleElement = document.querySelector("#role");
let roleIndex = 0;
setInterval(() => {
  roleIndex = (roleIndex + 1) % roles.length;
  roleElement.textContent = roles[roleIndex];
}, 2500);

// Visitor counter logic
// Replace with your own Lambda Function URL (Terraform output: function_url)
const COUNTER_API_URL = "https://YOUR-FUNCTION-URL-ID.lambda-url.us-east-1.on.aws/";

const counter = document.querySelector(".counter-number");

async function updateCounter() {
  try {
    const response = await fetch(COUNTER_API_URL);
    const data = await response.json();
    counter.textContent = `Views: ${data.views}`;
  } catch (error) {
    counter.textContent = "Views: unavailable";
    console.error("Visitor counter request failed", error);
  }
}

updateCounter();
