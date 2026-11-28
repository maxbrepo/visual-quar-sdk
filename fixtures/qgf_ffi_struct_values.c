#include <stdint.h>

typedef struct {
    int32_t x;
    double y;
    uint32_t flags;
} QGFPoint;

QGFPoint qgf_make_point(int32_t x, double y, uint32_t flags) {
    QGFPoint point = {x, y, flags};
    return point;
}

double qgf_point_sum(QGFPoint point) {
    return (double)point.x + point.y + (double)point.flags;
}

QGFPoint qgf_make_point_signed(int32_t x, double y, int32_t flags) {
    QGFPoint point = {x, y, (uint32_t)flags};
    return point;
}

#include <stddef.h>
typedef struct { int32_t tag; float x; double y; } QGFFloatPoint;
QGFFloatPoint qgf_make_float_point(int32_t tag, float x, double y) {
    QGFFloatPoint point = {tag, x, y};
    return point;
}
double qgf_float_point_sum(QGFFloatPoint point) {
    return point.tag + (double)point.x + point.y;
}
int32_t qgf_fill_float_point(QGFFloatPoint *out) {
    if (!out) return -1;
    *out = qgf_make_float_point(3, 16777217.0f, 0.125);
    return 0;
}
uint64_t qgf_float_point_size(void) { return sizeof(QGFFloatPoint); }
uint64_t qgf_float_point_alignment(void) { return _Alignof(QGFFloatPoint); }
uint64_t qgf_float_point_tag_offset(void) { return offsetof(QGFFloatPoint, tag); }
uint64_t qgf_float_point_x_offset(void) { return offsetof(QGFFloatPoint, x); }
uint64_t qgf_float_point_y_offset(void) { return offsetof(QGFFloatPoint, y); }
