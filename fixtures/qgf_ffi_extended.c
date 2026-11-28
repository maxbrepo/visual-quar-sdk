#include <stdint.h>

int64_t qgf_add64(int64_t a, int64_t b) { return a + b; }
uint64_t qgf_add_unsigned64(uint64_t a, uint64_t b) { return a + b; }
float qgf_multiply_f32(float a, float b) { return a * b; }
double qgf_multiply_f64(double a, double b) { return a * b; }
static int32_t last_value = 0;
void qgf_set_value(int32_t value) { last_value = value; }
int32_t qgf_get_value(void) { return last_value; }

/* Distinct weights expose incorrect argument ordering and ABI classes. */
double qgf_mixed_scalars(int32_t a, float b, double c, int32_t d) {
    return a + 10.0 * b + 100.0 * c + 1000.0 * d;
}
static double last_mixed_value;
void qgf_set_mixed(int32_t a, float b, double c, int32_t d) {
    last_mixed_value = qgf_mixed_scalars(a, b, c, d);
}
double qgf_get_mixed(void) { return last_mixed_value; }
