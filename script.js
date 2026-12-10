document.addEventListener("DOMContentLoaded", function () {

    const role = document.getElementById("role");
    const skills = document.getElementById("skills-field");

    if (role && skills) {

        function updateForm() {

            if (role.value === "jobseeker") {
                skills.style.display = "block";
            } else {
                skills.style.display = "none";
            }

        }

        role.addEventListener("change", updateForm);

        updateForm();
    }

});