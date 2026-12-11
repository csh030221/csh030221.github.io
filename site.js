if (location.hostname === "khu-csh.exuberantoffer64.chatgpt.site") {
  location.replace("https://csh030221.github.io/" + location.search + location.hash);
}

const sections = [...document.querySelectorAll("main section[id]")];
const links = [...document.querySelectorAll("nav a")];

function highlight() {
  const end = window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 2;
  const active = end ? sections[sections.length - 1] :
    sections.filter(section => section.getBoundingClientRect().top <= 155).pop() || sections[0];
  for (const link of links) {
    if (link.hash === (active.id === "profile" ? "#top" : "#" + active.id)) link.setAttribute("aria-current", "location");
    else link.removeAttribute("aria-current");
  }
}

window.addEventListener("scroll", highlight, { passive: true });
window.addEventListener("resize", highlight);
highlight();

const projectDetails = [...document.querySelectorAll("#projects details")];
let closedBeforePrint = [];
window.addEventListener("beforeprint", () => {
  closedBeforePrint = projectDetails.filter(detail => !detail.open);
  closedBeforePrint.forEach(detail => { detail.open = true; });
});
window.addEventListener("afterprint", () => {
  closedBeforePrint.forEach(detail => { detail.open = false; });
  closedBeforePrint = [];
});
document.querySelector("#print").addEventListener("click", () => window.print());
