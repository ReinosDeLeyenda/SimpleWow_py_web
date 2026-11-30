<?php
/**
 * Plugin Name: SimpleWoW Chat - Reinos de Leyenda
 * Description: Cliente web de chat para Reinos de Leyenda (WoW 3.3.5a). Shortcode: [simplewow_chat]
 * Version: 0.26
 * Author: Reinos de Leyenda
 */
if (!defined('ABSPATH')) exit;

add_action('admin_menu', function () {
    add_options_page('SimpleWoW Chat', 'SimpleWoW Chat', 'manage_options', 'simplewow-chat', 'sw_settings_html');
});

add_action('admin_init', function () {
    register_setting('sw_opts', 'sw_api_url', ['default' => 'http://127.0.0.1:8000']);
    register_setting('sw_opts', 'sw_host', ['default' => 'wow.reinosdeleyenda.org']);
    register_setting('sw_opts', 'sw_port', ['default' => '3724']);
});

function sw_settings_html() {
    echo '<div class="wrap"><h1>SimpleWOW Chat - Reinos de Leyenda</h1><form method="post" action="options.php">';
    settings_fields('sw_opts');
    echo '<table class="form-table">';
    echo '<tr><th>URL interna API Python</th><td><input type="text" name="sw_api_url" value="' . esc_attr(get_option('sw_api_url', 'http://127.0.0.1:8000')) . '" class="regular-text"></td></tr>';
    echo '<tr><th>Host Auth Server</th><td><input type="text" name="sw_host" value="' . esc_attr(get_option('sw_host', 'wow.reinosdeleyenda.org')) . '" class="regular-text"></td></tr>';
    echo '<tr><th>Puerto Auth Server</th><td><input type="number" name="sw_port" value="' . esc_attr(get_option('sw_port', '3724')) . '" class="small-text"></td></tr>';
    echo '</table>';
    submit_button();
    echo '</form><p>Usa el shortcode <code>[simplewow_chat]</code> en cualquier pagina.</p></div>';
}

function sw_handle_proxy() {
    check_ajax_referer('sw_chat_nonce', 'nonce');
    $base = rtrim(get_option('sw_api_url', 'http://127.0.0.1:8000'), '/');
    $endpoint = sanitize_text_field($_POST['endpoint'] ?? '');
    $method = ($_POST['method'] ?? 'GET') in ['GET', 'POST'] ? $_POST['method'] : 'GET';
    $payload = stripslashes($_POST['payload'] ?? '');
    if (!preg_match('#^/(connect|state/[a-f0-9]+|select/character|chat/send|disconnect)$#', $endpoint)) wp_send_json_error('Endpoint invalido', 400);
    $args = ['method' => $method, 'timeout' => 10, 'headers' => ['Content-Type' => 'application/json']];
    if ($method === 'POST' && $payload !== '') $args['body'] = $payload;
    $resp = wp_remote_request($base . $endpoint, $args);
    if (is_wp_error($resp)) wp_send_json_error($resp->get_error_message(), 502);
    $code = wp_remote_retrieve_response_code($resp);
    $body = json_decode(wp_remote_retrieve_body($resp), true);
    if ($code >= 400) wp_send_json_error($body['detail'] ?? 'Error API', $code);
    wp_send_json_success($body);
}
add_action('wp_ajax_simplewow_proxy', 'sw_handle_proxy');
add_action('wp_ajax_nopriv_simplewow_proxy', 'sw_handle_proxy');

add_shortcode('simplewow_chat', function () {
    $url = plugin_dir_url(__FILE__);
    wp_enqueue_style('simplewow-css', $url . 'simplewow.css', [], '0.26');
    wp_enqueue_script('simplewow-js', $url . 'simplewow.js', [], '0.26', true);
    wp_localize_script('simplewow-js', 'SW_CFG', [
        'ajax_url' => admin_url('admin-ajax.php'),
        'nonce'    => wp_create_nonce('sw_chat_nonce'),
        'host'     => get_option('sw_host', 'wow.reinosdeleyenda.org'),
        'port'     => get_option('sw_port', '3724'),
    ]);
    return '<div id="sw-chat-container"><h3><span id="sw-header-title">Reinos de Leyenda - Chat</span><button id="sw-disconnect-btn" class="sw-btn" style="display:none;padding:5px 10px;font-size:12px;">Desconectar</button></h3><div id="sw-view-login" style="max-width:380px;margin:auto;"><input type="text" id="sw-user" class="sw-input" placeholder="Usuario de cuenta"><input type="password" id="sw-pass" class="sw-input" placeholder="Contrasena"><button id="sw-btn-connect" class="sw-btn" style="width:100%;">Conectar</button><div id="sw-login-error" style="color:#F87171;font-size:13px;margin-top:8px;"></div></div><div id="sw-view-chars" style="display:none;max-width:460px;margin:auto;"><p style="color:#7DD3FC;font-weight:600;margin-top:0;">Selecciona tu personaje:</p><div id="sw-chars-list"></div></div><div id="sw-view-chat" style="display:none;"><div id="sw-messages"></div><div class="sw-row"><select id="sw-channel" class="sw-select" style="width:140px;margin:0;"><option value="Guild">Hermandad (/g)</option><option value="Officer">Oficial (/o)</option><option value="Say">Decir (/s)</option><option value="Yell">Gritar (/y)</option><option value="Party">Grupo (/p)</option><option value="Raid">Banda (/ra)</option><option value="Whisper">Susurrar (/w)</option><option value="Channel">Canal (/1)</option></select><input type="text" id="sw-target" class="sw-input" placeholder="Destino / Canal" style="width:145px;margin:0;"><input type="text" id="sw-msg" class="sw-input" placeholder="Escribe un mensaje..." style="flex:1;margin:0;"><button id="sw-btn-send" class="sw-btn">Enviar</button></div></div><div id="sw-logs"></div></div>';
});
