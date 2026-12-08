#version 440
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform Preview {
    mat4 qt_Matrix;
    float qt_Opacity;
    float amount;
};
layout(binding = 1) uniform sampler2D source;

void main() {
    vec4 pixel = texture(source, qt_TexCoord0);
    vec3 rgb = pixel.rgb;
    float luma = dot(rgb, vec3(0.2126, 0.7152, 0.0722));
    float shadows = 1.0 - smoothstep(0.10, 0.60, luma);
    float toe = smoothstep(0.0, 0.022, luma);
    float lift = 0.52 * sqrt(luma) * shadows * toe;
    vec3 tinted = mix(vec3(luma), rgb, 0.15);
    vec3 lifted = tinted + lift * vec3(0.72, 1.08, 1.03);
    vec3 filtered = mix(rgb, lifted, amount * shadows);
    fragColor = vec4(clamp(filtered, 0.0, 1.0), pixel.a) * qt_Opacity;
}
