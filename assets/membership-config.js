window.OANDO_MEMBERSHIP_AVAILABILITY = Object.freeze({
  applicationDeadline: null,
  seatsRemaining: null
});

document.addEventListener('DOMContentLoaded', function () {
  const config = window.OANDO_MEMBERSHIP_AVAILABILITY;
  if (!config.applicationDeadline) return;

  document.querySelectorAll('[data-availability-badge]').forEach(function (badge) {
    let text = 'Applications close ' + config.applicationDeadline;
    if (Number.isInteger(config.seatsRemaining) && config.seatsRemaining >= 0 && config.seatsRemaining <= 15) {
      text += ' · ' + config.seatsRemaining + ' of 15 seats remaining';
    }
    badge.textContent = text;
    badge.hidden = false;
  });
});
