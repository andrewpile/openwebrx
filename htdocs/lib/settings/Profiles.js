$.fn.profiles = function() {
    // Current page with another action in place of the profile
    var actionUrl = function(action) {
        return document.URL.replace(/(\/sdr\/[^\/]+)\/profile\/([^\/]+)$/, '$1/' + action + '/$2');
    };

    var post = function(url) {
        $('<form method="POST">').attr('action', url).appendTo('body').trigger('submit');
    };

    this.each(function() {
        $(this).on('click', '.move-down', function() {
            post(actionUrl('moveprofiledown'));
            return false;
        });

        $(this).on('click', '.move-up', function() {
            post(actionUrl('moveprofileup'));
            return false;
        });

        $(this).on('click', '.clone', function() {
            location.replace(actionUrl('newprofile'));
            return false;
        });
    });
}
