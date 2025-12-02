$(document).ready(function() {
    // Use event delegation for the 'How to find' button
    $(document).on('click', '.how-to-find-btn', function() {
        const itemName = $(this).data('item-name').trim(); //
        $('#howToFindModalLabel').text(`How to find ${itemName}`);
        $('#howToFindContent').html('<i>Loading...</i>');
        $('#howToFindModal').modal('show');

        fetch('/gemini/how-to-find', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ item_name: itemName }),
        })
        .then(response => response.json())
        .then(data => {
            if (data.error) {
                $('#howToFindContent').text(`Error: ${data.error}`);
            } else {
                $('#howToFindContent').text(data.text);
            }
        })
        .catch(error => {
            $('#howToFindContent').text('An error occurred while fetching information.');
            console.error('Error:', error);
        });
    });

    function toggleFormSections() {
        const selectedCategory = $("#cat_name").val();
        // Hide everything first
        $('#secondary_form, #fish, #sea_creature, #fossil, #bug, #secondary').hide();
        // Then show the relevant section
        if (selectedCategory && selectedCategory !== "empty") {
            $("#secondary_form").show();
            $("#secondary").show();
            $('#' + selectedCategory).show();
        }
    }
    // Check if the category selector exists on the page before adding a listener
    if ($("#cat_name").length) {
        toggleFormSections();
        $("#cat_name").on("change", toggleFormSections);
    }
});