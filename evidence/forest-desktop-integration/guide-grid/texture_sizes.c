#include "../../../native/desktop.c"

extern void lean_initialize_runtime_module(void);

int main(int argc, char **argv) {
    if (argc != 3 || (size_t)snprintf(original_content, sizeof(original_content), "%s", argv[1]) >= sizeof(original_content))
        return 2;
    if (!open_cabinet_library()) return 3;
    lean_initialize_runtime_module();
    FILE *expected = fopen(argv[2], "r");
    if (!expected) return 4;
    char name[256];
    unsigned width, height, count = 0;
    while (fscanf(expected, "%255s %u %u", name, &width, &height) == 3) {
        lean_object *asset = lean_mk_string(name);
        lean_object *result = terria_original_texture_size(asset);
        uint64_t packed = lean_unbox_uint64(lean_io_result_get_value(result));
        lean_dec(asset);
        lean_dec(result);
        if ((uint32_t)packed != width || (uint32_t)(packed >> 32) != height) {
            fprintf(stderr, "%s got %u x %u, expected %u x %u\n",
                name, (uint32_t)packed, (uint32_t)(packed >> 32), width, height);
            return 1;
        }
        count++;
    }
    fclose(expected);
    printf("PASS %u original item and UI texture sizes through the production header reader.\n", count);
    return count > 0 ? 0 : 1;
}
