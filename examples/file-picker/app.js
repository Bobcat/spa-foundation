import { pickFiles } from "../../core/src/FilePicker.js";

for (const button of document.querySelectorAll("button")) {
  const output = document.createElement("output");
  button.append(output);
  const report = count => {
    output.textContent = count ? count === 1 ? "1 file" : `${count} files` : "Cancelled";
  };

  if (button.id === "native") {
    if (typeof window.showOpenFilePicker !== "function") button.querySelector("small").textContent = "Unavailable here · uses A";
    button.onclick = async () => {
      output.textContent = "";
      try {
        report((await pickFiles({ multiple: true })).length);
      } catch (error) {
        output.textContent = error.name;
      }
    };
  } else {
    const input = button.nextElementSibling;
    button.onclick = () => {
      output.textContent = "";
      input.click();
    };
    input.onchange = () => {
      report(input.files.length);
      input.value = "";
    };
    input.oncancel = () => report(0);
  }
}
