$(document).ready(function() {
    $('.how-to-find-btn').on('click', function() {
        const itemName = $(this).data('item-name');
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
});