// {% if reload %}

function connect_live_reloading_WS() {
	let live_reloading_ws = new WebSocket(
		`${window.location.protocol.replace("http", "ws")}//${
			window.location.host
		}{{url}}`,
	);
	live_reloading_ws.onmessage = (_) => {
		window.location.reload();
	};
	live_reloading_ws.onclose = () => {
		setTimeout(connect_live_reloading_WS, 1000);
	};
}
connect_live_reloading_WS();
// {% endif %}
