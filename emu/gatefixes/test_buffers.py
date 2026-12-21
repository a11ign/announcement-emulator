"""A11-812: a buffer NVDA has finished with is forgotten. `VBuf_destroyBuffer` did nothing, so every read of a tree added a whole buffer to the reader's memory and none left it."""
import ctypes, pathlib, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import standin

TREE = [{'ix': 0, 'depth': 0, 'role': 'rootWebArea', 'name': 'page'}]


def library_with_buffers(count):
    lib = standin.LocalLib(); lib.register_tree((1, 0), TREE)
    return lib, [lib.VBuf_createBuffer(None, 1, 0, 'gecko_ia2') for _ in range(count)]


class DestroyedBuffers(unittest.TestCase):
    def test_a_destroyed_buffer_is_forgotten_and_the_others_stay(self):
        lib, (by_reference, by_handle, by_number, live) = library_with_buffers(4)
        lib.VBuf_destroyBuffer(ctypes.byref(lib.VBufRemote_bufferHandle_t(by_reference)))      # as NVDA's VirtualBuffer passes it
        lib.VBuf_destroyBuffer(lib.VBufRemote_bufferHandle_t(by_handle))
        lib.VBuf_destroyBuffer(by_number)
        self.assertEqual(list(lib.buffers), [live])

    def test_destroying_a_buffer_that_is_not_there_is_no_error(self):
        lib, (live,) = library_with_buffers(1)
        lib.VBuf_destroyBuffer(live + 1)
        self.assertEqual(list(lib.buffers), [live])


if __name__ == '__main__': unittest.main()
