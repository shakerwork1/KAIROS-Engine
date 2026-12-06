//! Lock-free single-producer / single-consumer frame hand-off queue (`rtrb`).

use kairos_core::Frame;

pub struct FrameQueue {
    pub capacity: usize,
    producer: rtrb::Producer<Frame>,
    consumer: rtrb::Consumer<Frame>,
}

/// Split producer/consumer endpoints so each can move to its own thread.
pub fn frame_queue_parts(
    capacity: usize,
) -> (rtrb::Producer<Frame>, rtrb::Consumer<Frame>) {
    rtrb::RingBuffer::new(capacity.max(2))
}

pub fn frame_queue(capacity: usize) -> FrameQueue {
    let capacity = capacity.max(2);
    let (producer, consumer) = rtrb::RingBuffer::new(capacity);
    FrameQueue {
        capacity,
        producer,
        consumer,
    }
}

impl FrameQueue {
    pub fn try_push(&mut self, frame: Frame) -> bool {
        self.producer.push(frame).is_ok()
    }

    pub fn try_pop(&mut self) -> Option<Frame> {
        self.consumer.pop().ok()
    }
}
