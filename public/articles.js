export const categories = ["All", "Engineering", "Cloud", "Testing"];

export const articles = [
  {
    category: "Engineering", minutes: 3, title: "A signup endpoint you can test",
    summary: "Turn a newsletter form into a small API with clear inputs and outcomes.",
    body: [
      "Validate the request on the server, even when the browser has already checked it. Keep the data contract small: one email field and a predictable response.",
      "Normalize the address and put a uniqueness constraint in the database. That way, the same click sent twice cannot create two rows. An integration test can submit the same address twice and confirm it was saved once."
    ]
  },
  {
    category: "Cloud", minutes: 3, title: "Static pages, separate backend",
    summary: "Serve the frontend from object storage and keep writes on a dedicated API.",
    body: [
      "Static files and API requests have different jobs. Static pages are read often and can be cached. A newsletter signup writes to a database, so it needs a backend and must not be cached.",
      "A distribution can route both from one hostname. In the reference deployment, CloudFront uses a private S3 bucket for static files and routes /api/* to the backend running on EC2."
    ]
  },
  {
    category: "Testing", minutes: 3, title: "Test the retry, not just the click",
    summary: "A good test covers the path users take when a connection is unreliable.",
    body: [
      "Suppose a signup succeeds on the server but the response disappears. The browser will allow another attempt, and the server must treat the retry safely.",
      "Test your endpoint through HTTP: send the same valid request twice, check both responses, and inspect the temporary database to make sure only one row was persisted."
    ]
  },
  {
    category: "Engineering", minutes: 2, title: "The details element earns its keep",
    summary: "Use built-in HTML for simple controls before adding custom JavaScript.",
    body: [
      "Native details and summary elements provide a useful disclosure interaction. Users can reach the control with a keyboard and expand or collapse it without custom focus logic.",
      "Give each summary a label that makes sense on its own. If a layout changes, keep the underlying document order in sync with the visual order."
    ]
  },
  {
    category: "Cloud", minutes: 3, title: "Give deploys just enough access",
    summary: "A static deploy job should be able to upload assets, not administer the account.",
    body: [
      "Scope the deploy identity to the precise bucket and prefix it owns. Use an assumed role and temporary credentials rather than storing long-lived credentials with the app.",
      "Keep the deploy identity separate from the runtime identity. This demo's EC2 app writes to a local database, so it needs no application permissions on S3."
    ]
  },
  {
    category: "Testing", minutes: 2, title: "Test what your browser actually does",
    summary: "Start from inputs and visible behaviour rather than implementation trivia.",
    body: [
      "A category button changes both the visible article list and its count. A meaningful test checks the result users can see, rather than the internal name of the handler.",
      "Run the page at a narrow width and check labels and focus with a keyboard. Hit the API over HTTP as well as running fast unit tests."
    ]
  }
];

export function filterArticles(category, posts = articles) {
  return category === "All" ? [...posts] : posts.filter(post => post.category === category);
}
