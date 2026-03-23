function showSpinner() {
    document.getElementById("spinner").classList.remove("hidden");
}

function validateForm() {
    let message = document.getElementById("message").value;
    if (message.trim() === "") {
        alert("Please enter a message.");
        return false;
    }
    return true;
}