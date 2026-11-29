// Hands the kit's moment loader (assets/moments, copied unchanged from tasteskill) to the React app. It is added
// as a plain <script type="module"> at runtime, so the browser fetches the kit's files as static files: Vite's dev
// server will not let app code import() files from public/, and the production build leaves them untouched.
// Importing the loader also starts it: it mounts every [data-moment] already on the page.
import moments from "/assets/moments/moments.js";

window.__moments = moments;
window.dispatchEvent(new Event("moments-ready"));
